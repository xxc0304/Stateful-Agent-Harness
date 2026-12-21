"""Serve Qwen3 base or a PEFT adapter through the same loopback endpoint."""
import argparse
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import re
from uuid import uuid4

from .train_qlora import render


def parse_reply(text):
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()
    calls = []
    for block in re.findall(r"<tool_call>\s*(.*?)\s*</tool_call>", text, flags=re.S):
        try:
            call = json.loads(block)
            if not isinstance(call.get("name"), str) or not isinstance(call.get("arguments"), dict):
                continue
        except (ValueError, AttributeError):
            continue
        calls.append(dict(id=f"call_{uuid4().hex}", type="function", function=dict(
            name=call["name"], arguments=json.dumps(call["arguments"]))))
    message = {"role": "assistant", "content": text}
    if calls:
        message["content"] = re.sub(r"<tool_call>.*?</tool_call>", "", text, flags=re.S).strip()
        message["tool_calls"] = calls
    return message


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--model-id", default="Qwen3-4B")
    parser.add_argument("--adapter-path")
    parser.add_argument("--port", type=int, default=18049)
    args = parser.parse_args()

    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(args.model, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(args.model, local_files_only=True,
                                                dtype=torch.bfloat16).to("cuda")
    if args.adapter_path:
        from peft import PeftModel
        model = PeftModel.from_pretrained(model, args.adapter_path, is_trainable=False)
    model.eval()

    class Handler(BaseHTTPRequestHandler):
        def reply(self, payload, status=200):
            data = json.dumps(payload).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path == "/v1/models":
                self.reply({"data": [{"id": args.model_id}]})
            else:
                self.reply({"error": "not_found"}, 404)

        def do_POST(self):
            if self.path != "/v1/chat/completions":
                self.reply({"error": "not_found"}, 404)
                return
            try:
                request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                if request.get("model") != args.model_id:
                    raise ValueError("Unknown model ID")
                prompt = render(tokenizer, request["messages"], request.get("tools"), True)
            except (ValueError, KeyError, TypeError) as error:
                self.reply({"error": str(error)}, 400)
                return
            inputs = tokenizer(prompt, return_tensors="pt", add_special_tokens=False).to("cuda")
            length = inputs.input_ids.shape[1]
            with torch.inference_mode():
                output = model.generate(**inputs, max_new_tokens=256, do_sample=False)[0, length:]
            message = parse_reply(tokenizer.decode(output, skip_special_tokens=True))
            self.reply(dict(choices=[dict(message=message, finish_reason="tool_calls" if message.get("tool_calls")
                                          else "length" if len(output) == 256 else "stop")],
                            usage=dict(prompt_tokens=length, completion_tokens=len(output),
                                       total_tokens=length + len(output))))

    with HTTPServer(("127.0.0.1", args.port), Handler) as server:
        print(f"Ready on 127.0.0.1:{args.port}", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
