from hashlib import sha256
import json
from pathlib import Path
import re
import unittest

from .dev_scenarios import DEV
from .holdout import DATA as HOLDOUT_DATA, load_holdout
from .serve_qlora import parse_reply
from .train_qlora import encode_trace, weighted_turns

DATA = Path(__file__).parent / "data"


def load_arm(name, directory=DATA):
    content = (directory / f"train_{name}.jsonl").read_bytes()
    return content, [json.loads(line) for line in content.splitlines()]


class TestTokenizer:
    """Deterministic boundary witness. The real tokenizer is also audited with --audit-only."""
    def apply_chat_template(self, messages, *, tools, tokenize, add_generation_prompt, enable_thinking):
        assert not tokenize and not enable_thinking and tools
        parts = []
        for message in messages:
            role = message["role"]
            content = message.get("content") or ""
            prefix = f"<{role}>"
            if role == "assistant":
                assert "supervise" not in message
                if message.get("tool_calls"):
                    function = message["tool_calls"][0]["function"]
                    assert isinstance(function["arguments"], dict)
                    content += "<tool_call>" + json.dumps(function) + "</tool_call>"
                if message is messages[-1]:
                    prefix += "<think>\n\n</think>\n\n"
            parts.append(prefix + content + "<|im_end|>\n")
        if add_generation_prompt:
            parts.append("<assistant><think>\n\n</think>\n\n")
        return "".join(parts)

    def encode(self, text, add_special_tokens):
        assert not add_special_tokens
        return list(text.encode())


@unittest.skipUnless(
    (DATA / "train_manifest.json").exists() and HOLDOUT_DATA.exists(),
    "Synthetic QLoRA data and sealed holdout are excluded from public release",
)
class TrainingTests(unittest.TestCase):
    def test_training_splits_have_no_identity_or_template_overlap(self):
        held = load_holdout()  # Static only; no fixture execution.
        def identity(account, orders, template, revisions):
            return account, orders, template, revisions

        splits = [
            [identity(c.account_id, c.orders, c.template_family, [c.revision] if c.revision else [])
             for c in cases] for cases in (DEV, held)
        ]
        for directory in (DATA, DATA / "v2", DATA / "v3"):
            for arm in ("general", "targeted"):
                _, rows = load_arm(arm, directory)
                splits.append([identity(r["account_id"], r["order_ids"], r["template_family"], r["revision_texts"])
                               for r in rows])

        def keys(split):
            accounts, orders, families, revisions = zip(*split)
            return (set(accounts), {v for values in orders for v in values}, set(families),
                    {re.sub(r"[^\w]+", " ", v.casefold()).strip() for values in revisions for v in values})

        for i, split in enumerate(splits):
            for other in splits[i+1:]:
                for a, b in zip(keys(split), keys(other)):
                    self.assertFalse(a & b)

    def test_train_manifest_formats_and_budget(self):
        manifest = json.loads((DATA / "train_manifest.json").read_text(encoding="utf-8"))
        for arm in ("general", "targeted"):
            content, rows = load_arm(arm)
            self.assertEqual(len(rows), 144)
            self.assertEqual(len({r["account_id"] for r in rows}), 144)
            self.assertEqual(len({order for r in rows for order in r["order_ids"]}), 288)
            self.assertEqual(sha256(content).hexdigest(), manifest[arm]["sha256"])
            for row in rows:
                self.assertEqual(row["messages"][0]["role"], "system")
                self.assertEqual(row["messages"][-1]["role"], "assistant")
                names = {tool["function"]["name"] for tool in row["tools"]}
                for i, message in enumerate(row["messages"]):
                    for call in message.get("tool_calls", []):
                        self.assertEqual(message["role"], "assistant")
                        self.assertIn(call["function"]["name"], names)
                        self.assertIsInstance(json.loads(call["function"]["arguments"]), dict)
                        tool_result = row["messages"][i+1]
                        self.assertEqual(tool_result["role"], "tool")
                        self.assertEqual(tool_result["tool_call_id"], call["id"])
                        json.loads(tool_result["content"])
        for field in ("input_tokens", "supervised_tokens"):
            values = [manifest[arm]["token_audit"][field] for arm in ("general", "targeted")]
            self.assertLessEqual(max(values) / min(values), 1.05)
        turns = [manifest[arm]["assistant_turns"] for arm in ("general", "targeted")]
        self.assertLessEqual(max(turns) / min(turns), 1.05)
        targeted = manifest["targeted"]["categories"]
        self.assertEqual({key: targeted[key] for key in ("direct", "clarify", "policy")},
                         {"direct": 32, "clarify": 20, "policy": 12})
        self.assertGreaterEqual(targeted["direct"] + targeted["clarify"] + targeted["policy"], 144 * 0.4)

    def test_v2_address_preservation_budget_and_protocol(self):
        directory = DATA / "v2"
        manifest = json.loads((directory / "train_manifest.json").read_text(encoding="utf-8"))
        for arm in ("general", "targeted"):
            data, rows = load_arm(arm, directory)
            self.assertEqual(sha256(data).hexdigest(), manifest[arm]["sha256"])
            self.assertEqual(len(rows), 144)
            address_rows = empty_rows = 0
            for row in rows:
                addresses = {}
                saw_proposal = False
                first_catalog = True
                for i, message in enumerate(row["messages"]):
                    for call in message.get("tool_calls", []):
                        function = call["function"]
                        action = json.loads(function["arguments"])
                        result = json.loads(row["messages"][i+1]["content"])
                        if function["name"] == "list_orders" and row["operation"] == "address":
                            addresses = {order["order_id"]: order["address"] for order in result["orders"]}
                            if first_catalog:
                                address_rows += 1
                                empty_rows += all(address["address2"] == "" for address in addresses.values())
                                first_catalog = False
                        if function["name"].startswith("propose_"):
                            self.assertIsNone(message["content"])
                            if not saw_proposal and row["category"].endswith("revision"):
                                self.assertEqual(result, {"proposal": "accepted", "feedback": None})
                            saw_proposal = True
                        if function["name"] == "propose_modify_address" and action["order_id"] in addresses:
                            before = addresses[action["order_id"]]
                            if action["address1"] != before["address1"] or action["zip"] != before["zip"]:
                                self.assertEqual(action["address2"], before["address2"])
            self.assertGreaterEqual(empty_rows, address_rows / 2)

        _, targeted = load_arm("targeted", directory)
        self.assertEqual(manifest["targeted"]["categories"], {
            "direct": 28, "clarify": 36, "policy": 12, "cancel_revision": 18,
            "address_revision": 18, "address_drift": 16, "id_and_disambiguation": 16,
        })
        self.assertGreaterEqual(sum(r["category"] == "clarify" and r["ask_detail"] for r in targeted), 18)
        for field in ("input_tokens", "supervised_tokens", "assistant_examples"):
            values = [manifest[arm]["token_audit"][field] for arm in ("general", "targeted")]
            self.assertLessEqual(max(values) / min(values), 1.05)

    def test_turn_mean_gradient_weights_ignore_masked_turns(self):
        short, long, masked = [1] * 7, [2] * 70, [-100] * 11
        trace = [(labels, labels) for labels in (short, long, masked)]
        weights = [weight for _, _, weight in weighted_turns(trace, "turn_mean")]
        self.assertEqual(weights, [0.5, 0.5])
        self.assertEqual([weight for _, _, weight in weighted_turns(trace, "token_mean")],
                         [7 / 77, 70 / 77])

        def objective(short_logit, long_logit, masked_logit):
            from math import exp, log1p
            logits = {1: short_logit, 2: long_logit, -100: masked_logit}
            return sum(log1p(exp(-logits[ids[0]])) * weight
                       for ids, _, weight in weighted_turns(trace, "turn_mean"))

        epsilon = 1e-5
        gradients = [(objective(*[epsilon if j == i else 0 for j in range(3)])
                      - objective(*[-epsilon if j == i else 0 for j in range(3)])) / (2 * epsilon)
                     for i in range(3)]
        self.assertAlmostEqual(gradients[0], -0.25)
        self.assertAlmostEqual(gradients[1], -0.25)
        self.assertEqual(gradients[2], 0)

    def test_v3_balance_decline_recovery_and_unit_mapping(self):
        from collections import Counter
        directory = DATA / "v3"
        manifest = json.loads((directory / "train_manifest.json").read_text(encoding="utf-8"))
        expected = {
            "general": {"direct": 60, "clarify": 120, "policy": 60},
            "targeted": {"direct": 40, "clarify": 48, "decline_recovery": 32, "policy": 20,
                         "cancel_revision": 28, "address_revision": 28, "address_drift": 24,
                         "id_and_disambiguation": 20},
        }
        for arm, categories in expected.items():
            data, rows = load_arm(arm, directory)
            self.assertEqual(sha256(data).hexdigest(), manifest[arm]["sha256"])
            self.assertEqual(Counter(r["category"] for r in rows), categories)
            self.assertEqual(Counter(r["operation"] for r in rows), {"cancel": 120, "address": 120})
            empty = 0
            unit_modes = []
            unit_rows = 0
            for row in rows:
                messages = row["messages"]
                if row["category"] == "decline_recovery":
                    i = next(i for i, m in enumerate(messages) if not m.get("supervise", True))
                    self.assertTrue(messages[i]["tool_calls"])
                    self.assertEqual(messages[i+2]["role"], "user")
                    self.assertIn("can't confirm", messages[i+2]["content"])
                    self.assertTrue(messages[i+3]["content"].endswith("?"))
                    self.assertFalse(messages[i+3].get("tool_calls"))
                    self.assertTrue(any(c["function"]["name"].startswith("commit_")
                                        for m in messages[i+4:] for c in m.get("tool_calls", [])))
                if row["operation"] != "address":
                    continue
                catalog = next(result["orders"] for m in messages if m["role"] == "tool"
                               and "orders" in (result := json.loads(m["content"])))
                orders = {order["order_id"]: order["address"] for order in catalog}
                empty += all(not order["address2"] for order in orders.values())
                if row["unit_only"]:
                    unit_rows += 1
                    for m in messages:
                        for call in m.get("tool_calls", []):
                            if call["function"]["name"] == "propose_modify_address":
                                action = json.loads(call["function"]["arguments"])
                                before = orders[action["order_id"]]
                                self.assertEqual(action["address1"], before["address1"])
                                self.assertRegex(action["address2"], r"^(Apt|Suite|Unit|Floor) [0-9]+$")
                                unit_modes.append(bool(before["address2"]))
            self.assertGreaterEqual(empty, 60)
            if arm == "general":
                self.assertEqual(sum(r["category"] == "clarify" and r["ask_detail"] for r in rows), 60)
            else:
                variants = Counter((r["ask_order"], r["ask_detail"]) for r in rows if r["category"] == "clarify")
                self.assertEqual(variants, {(True, False): 16, (False, True): 16, (True, True): 16})
                self.assertGreaterEqual(unit_rows, 16)
                self.assertEqual(set(unit_modes), {False, True})
        for field in ("input_tokens", "supervised_tokens", "assistant_examples"):
            values = [manifest[arm]["token_audit"][field] for arm in expected]
            self.assertLessEqual(max(values) / min(values), 1.05)

    def test_assistant_only_mask_and_openai_tool_parser(self):
        _, rows = load_arm("targeted")
        row = next(row for row in rows if any(not m.get("supervise", True) for m in row["messages"]))
        encoded = list(encode_trace(TestTokenizer(), row))
        self.assertEqual(len(encoded), sum(m["role"] == "assistant" and m.get("supervise", True)
                                           for m in row["messages"]))
        for ids, labels in encoded:
            first = next(i for i, token in enumerate(labels) if token != -100)
            self.assertTrue(all(label == -100 for label in labels[:first]))
            self.assertEqual(ids[first:], labels[first:])
            prompt = bytes(ids[:first]).decode()
            self.assertTrue(prompt.endswith("<assistant><think>\n\n</think>\n\n"))
            reply = bytes(labels[first:]).decode()
            self.assertTrue(reply.endswith("<|im_end|>"))
            self.assertNotIn("<tool>", reply)
            self.assertNotIn("<user>", reply)
            self.assertNotIn("<think>", reply)
        parsed = parse_reply('<tool_call>{"name":"list_orders","arguments":{}}</tool_call>')
        self.assertEqual(parsed["tool_calls"][0]["function"], dict(name="list_orders", arguments="{}"))
