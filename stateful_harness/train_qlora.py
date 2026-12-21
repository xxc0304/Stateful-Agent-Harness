"""Train one matched QLoRA arm, or audit Qwen3 token alignment on CPU."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import random
from time import perf_counter

CONFIG = dict(seed=17, steps=144, lora_r=8, learning_rate=0.00005, warmup_ratio=0.1, weight_decay=0.01,
              schedule="cosine", max_length=4096,
              lora_alpha=16, target_modules=["q_proj", "v_proj"], quantization="nf4-double", dtype="bfloat16")


def wire_messages(messages):
    """Convert OpenAI argument strings to the native Qwen template input."""
    result = []
    for message in messages:
        message = {key: value for key, value in message.items() if key != "supervise"}
        if message.get("tool_calls"):
            message["tool_calls"] = [
                {**call, "function": {**call["function"], "arguments": json.loads(call["function"]["arguments"])}}
                for call in message["tool_calls"]
            ]
        result.append(message)
    return result


def render(tokenizer, messages, tools, generate):
    return tokenizer.apply_chat_template(wire_messages(messages), tools=tools,
                                         tokenize=False, add_generation_prompt=generate, enable_thinking=False)


def encode_trace(tokenizer, row):
    messages, tools = row["messages"], row["tools"]
    for i, message in enumerate(messages):
        if message["role"] != "assistant" or not message.get("supervise", True):
            continue
        prompt = render(tokenizer, messages[:i], tools, True)
        complete = render(tokenizer, messages[:i+1], tools, False)
        if not complete.startswith(prompt) or not complete.endswith("<|im_end|>\n"):
            raise ValueError(f"Assistant template mismatch in {row['id']} at turn {i}")
        ids = tokenizer.encode(complete[:-1], add_special_tokens=False)
        prefix = tokenizer.encode(prompt, add_special_tokens=False)
        if ids[:len(prefix)] != prefix or len(prefix) >= len(ids) or len(ids) > CONFIG["max_length"]:
            raise ValueError(f"Token boundary or sequence limit failure in {row['id']} at turn {i}")
        yield ids, [-100] * len(prefix) + ids[len(prefix):]


def batches(tokenizer, rows):
    return [list(encode_trace(tokenizer, row)) for row in rows]


def token_stats(encoded):
    sequences = [sequence for trace in encoded for sequence in trace]
    return dict(input_tokens=sum(len(ids) for ids, _ in sequences),
                supervised_tokens=sum(sum(label != -100 for label in labels) for _, labels in sequences),
                assistant_examples=len(sequences), max_sequence_tokens=max(len(ids) for ids, _ in sequences))


def weighted_turns(trace, mode):
    """Yield supervised sequences with trajectory-normalized loss weights."""
    turns = [(ids, labels, sum(label != -100 for label in labels)) for ids, labels in trace]
    turns = [(ids, labels, count) for ids, labels, count in turns if count]
    if not turns:
        raise ValueError("A training trajectory must have at least one supervised turn")
    if mode == "turn_mean":
        return [(ids, labels, 1 / len(turns)) for ids, labels, _ in turns]
    total = sum(count for _, _, count in turns)
    return [(ids, labels, count / total) for ids, labels, count in turns]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True, type=Path)
    parser.add_argument("--data", required=True, type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--audit-only", action="store_true")
    parser.add_argument("--loss-mode", choices=("token_mean", "turn_mean"), default="token_mean")
    parser.add_argument("--steps", type=int, default=CONFIG["steps"])
    args = parser.parse_args()
    if not args.audit_only and args.output is None:
        parser.error("--output is required for training")
    from transformers import AutoTokenizer
    tokenizer = AutoTokenizer.from_pretrained(args.model, local_files_only=True)
    data = args.data.read_bytes()
    rows = [json.loads(line) for line in data.splitlines()]
    encoded = batches(tokenizer, rows)
    stats = token_stats(encoded)
    print(json.dumps(stats), flush=True)
    if args.audit_only:
        return

    import torch
    from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
    from transformers import AutoModelForCausalLM, BitsAndBytesConfig, get_cosine_schedule_with_warmup, set_seed

    if args.steps != len(encoded):
        parser.error("The matched schedule requires one step per trajectory")
    config_bytes = (json.dumps(dict(CONFIG, steps=args.steps, loss_mode=args.loss_mode,
                                    enable_thinking=False), sort_keys=True) + "\n").encode()
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output / "training_config.json").write_bytes(config_bytes)
    (args.output / "training_manifest.json").write_text(json.dumps(dict(
        config_sha256=sha256(config_bytes).hexdigest(), data_sha256=sha256(data).hexdigest(),
        model=str(args.model.resolve()), **stats), indent=2) + "\n", encoding="utf-8")
    torch.cuda.reset_peak_memory_stats()
    started = perf_counter()
    set_seed(CONFIG["seed"])
    quantization = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                                    bnb_4bit_compute_dtype=torch.bfloat16, bnb_4bit_use_double_quant=True)
    base = AutoModelForCausalLM.from_pretrained(args.model, local_files_only=True, device_map={"": 0},
                                               quantization_config=quantization, dtype=torch.bfloat16)
    base.config.use_cache = False
    model = get_peft_model(prepare_model_for_kbit_training(base), LoraConfig(
        r=CONFIG["lora_r"], lora_alpha=CONFIG["lora_alpha"], lora_dropout=0,
        target_modules=CONFIG["target_modules"], task_type="CAUSAL_LM", bias="none"))
    optimizer = torch.optim.AdamW((p for p in model.parameters() if p.requires_grad),
                                  lr=CONFIG["learning_rate"], weight_decay=CONFIG["weight_decay"])
    scheduler = get_cosine_schedule_with_warmup(
        optimizer, num_warmup_steps=round(args.steps * CONFIG["warmup_ratio"]),
        num_training_steps=args.steps)
    order = list(range(len(encoded)))
    random.Random(CONFIG["seed"]).shuffle(order)
    model.train()
    with (args.output / "loss.jsonl").open("w", encoding="utf-8") as log:
        for step, index in enumerate(order, 1):
            trace = encoded[index]
            denominator = sum(sum(label != -100 for label in labels) for _, labels in trace)
            optimizer.zero_grad(set_to_none=True)
            total = 0.0
            for ids, labels, weight in weighted_turns(trace, args.loss_mode):
                loss = model(input_ids=torch.tensor([ids], device=model.device),
                             labels=torch.tensor([labels], device=model.device)).loss * weight
                if not torch.isfinite(loss).item():
                    raise RuntimeError(f"Non-finite loss at step {step}")
                loss.backward()
                total += loss.item()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            lr = optimizer.param_groups[0]["lr"]
            optimizer.step()
            scheduler.step()
            entry = json.dumps(dict(step=step, loss=total, learning_rate=lr, sample=rows[index]["id"],
                                    supervised_tokens=denominator))
            print(entry, file=log, flush=True)
            print(entry, flush=True)
    model.save_pretrained(args.output / "adapter")
    torch.cuda.synchronize()
    summary = dict(wall_seconds=perf_counter() - started,
                   peak_allocated_bytes=torch.cuda.max_memory_allocated(),
                   peak_reserved_bytes=torch.cuda.max_memory_reserved())
    (args.output / "runtime.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
