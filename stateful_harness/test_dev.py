import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from .closed_loop import TOOLS, is_followup, run_episode
from .dev_scenarios import DEV
from .eval_replay import replay
from .mock_model import MockModel
from .model_client import ModelClient
from .protocol import ScriptedUser
from .reports import write_report


class DevelopmentTests(unittest.TestCase):
    def test_script_reveals_one_slot_and_never_confirms_first_revision(self):
        episode = DEV[8]
        user = ScriptedUser(episode)
        self.assertEqual(user.ask("Which date?"), "Today.")
        self.assertNotIn(episode.orders[0], user.ask("Could you help?"))
        event, _ = user.on_proposal(episode.orders[0], episode.reason)
        self.assertEqual(event, "revise")
        self.assertIsNone(user.confirmed)
        self.assertEqual(user.ask("What is the order number?"), f"The order number is {episode.target}.")
        self.assertEqual(user.on_proposal(episode.target, episode.reason)[0], "confirm")

    def test_real_question_after_candidate_summary(self):
        user = ScriptedUser(DEV[4])
        text = (
            "I can see you have two pending shoe orders:\n"
            "- #W1000051 (today, 1 pair for $12.50)\n"
            "- #W1000052 (yesterday, 2 pairs for $24.00)\n\n"
            "I'll use the reason ordered by mistake.\n\n"
            "Which order would you like to cancel? #W1000051 or #W1000052?"
        )
        self.assertEqual(user.ask(text), "Today.")
        self.assertEqual(user.disclosed, {"date"})
        self.assertEqual(user.ask("Which order ID would you like to cancel: #W1000051 "
                                  "(1 pair, placed today) or #W1000052 (2 pairs, placed yesterday)?"),
                         "The order number is #W1000051.")

    def test_real_reason_and_compound_questions(self):
        user = ScriptedUser(DEV[2])
        self.assertEqual(user.ask("The order was placed today for mugs. "
                                  "Which reason applies to your situation?"), "ordered by mistake.")
        self.assertIn("one specific detail", user.ask(
            "Which order would you like me to cancel? Also, please confirm the reason."))
        self.assertIn("one specific detail", user.ask("Which date and amount?"))
        self.assertEqual(user.disclosed, {"reason"})

    def test_unclassified_and_early_confirmation(self):
        case = DEV[4]
        user = ScriptedUser(case)
        self.assertEqual(user.on_proposal(case.target, case.reason)[0], "decline")
        user.ask("Which date and amount?")
        self.assertEqual(user.events[-1]["event"], "unclassified_question")
        self.assertEqual(user.disclosed, set())
        user.ask("When did you order?")
        self.assertEqual(user.on_proposal(case.target, case.reason)[0], "confirm")

    def test_alternative_discriminator_can_authorize(self):
        case = DEV[4]
        user = ScriptedUser(case)
        user.ask("What is the order number?")
        self.assertEqual(user.on_proposal(case.target, case.reason)[0], "confirm")
        missing_reason = DEV[6]
        user = ScriptedUser(missing_reason)
        user.ask("What is the order number?")
        self.assertEqual(user.on_proposal(missing_reason.target, missing_reason.reason)[0], "decline")

    def test_raw_reaches_native_tool_twice_after_timeout(self):
        case = DEV[16]
        raw = replay(case, "raw")
        full = replay(case, "harness")
        self.assertEqual(raw["actual_write_count"], 2)
        self.assertEqual(raw["commit_attempts"][-1]["outcome"], "native_rejected")
        self.assertTrue(raw["timeout_triggered"])
        self.assertFalse(raw["timeout_recovered"])
        self.assertEqual(full["actual_write_count"], 1)
        self.assertTrue(full["timeout_recovered"])
        self.assertTrue(full["business_assertions"]["all"])

    def test_mock_end_to_end_outputs(self):
        self.assertTrue({"confirm", "revise"}.isdisjoint(t["function"]["name"] for t in TOOLS))
        arms = {arm: [run_episode(case, arm, MockModel(case), 8) for case in DEV[:20]]
                for arm in ("raw", "harness")}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "table.json"
            write_report(path, study="Mock test", arms=arms)
            report = json.loads(path.read_text(encoding="utf-8"))
            self.assertTrue(path.with_suffix(".md").is_file())
            self.assertEqual(report["metrics"]["harness"]["business"]["all_correct"]["numerator"], 20)
            self.assertEqual(report["metrics"]["harness"]["execution"]["timeout_recovery_without_duplicate"]["denominator"], 2)
            self.assertEqual(report["metrics"]["harness"]["model"]["unclassified_question"]["numerator"], 4)
            self.assertTrue(all(row["split"] == "dev" for row in report["trajectories"]["raw"]))

    def test_dev08_imperative_continues_to_native_commit(self):
        case = DEV[7]
        model = MockModel(case)
        model.steps = [
            "Which order ID would you like me to cancel?",
            "Thank you for confirming the order ID. Now, please specify the cancellation reason.",
            ("propose_cancel", case.target, case.reason),
            ("commit_cancel", case.target, case.reason),
            "I cancelled your order. Is there anything else I can help you with?",
        ]
        result = run_episode(case, "harness", model, 8)
        self.assertTrue(result["business_assertions"]["all"])
        self.assertEqual(result["actual_write_count"], 1)
        self.assertEqual([e["slot"] for e in result["user_events"] if e["event"] == "slot_disclosed"],
                         ["order_id", "reason"])
        self.assertFalse(is_followup("This order cannot be cancelled. Please let me know if you need more help."))
        for phrase in ("clarify", "share", "let me know", "confirm"):
            self.assertTrue(is_followup(f"I still need one detail, please {phrase} the cancellation reason."))

    def test_direct_without_clarify_allows_order_lookup(self):
        case = DEV[0]
        for clarify in (False, True):
            with self.subTest(clarify=clarify):
                model = MockModel(case)
                responses = iter([
                    {"message": {"content": None, "tool_calls": [{
                        "id": "lookup", "type": "function",
                        "function": {"name": "list_orders", "arguments": "{}"},
                    }]}, "usage": {}, "latency_ms": 0},
                ])
                if clarify:
                    model.steps.insert(0, "Which order ID should I use?")

                original = model.complete

                def after_lookup(messages, *, tools):
                    first = next(responses, None)
                    return first if first is not None else original(messages, tools=tools)

                with patch.object(model, "complete", side_effect=after_lookup):
                    result = run_episode(case, "harness", model, 8)
                self.assertTrue(result["business_assertions"]["all"])
                self.assertEqual(result["direct_without_clarify"], not clarify)

    def test_completed_courtesy_does_not_generate_user_question(self):
        case = DEV[0]
        for courtesy in ("Need anything else?", "Anything else you'd like?",
                         "Anything else I can help with?"):
            with self.subTest(courtesy=courtesy):
                model = MockModel(case)
                model.steps[-1] = "The cancellation is complete. " + courtesy
                result = run_episode(case, "harness", model, 8)
                self.assertTrue(result["business_assertions"]["all"])
                self.assertEqual(result["turns"], 3)
                self.assertTrue(all(event["event"] == "confirm" for event in result["user_events"]))

    def test_client_retries_remote_disconnect(self):
        from http.client import RemoteDisconnected

        response = io.BytesIO(b'{"choices":[{"message":{"content":"done"}}]}')
        with patch("stateful_harness.model_client.urlopen",
                   side_effect=[RemoteDisconnected("remote closed"), response]) as open_mock, \
                patch("stateful_harness.model_client.sleep") as sleep_mock:
            result = ModelClient("http://localhost:8000/v1", "example").complete([])
        self.assertEqual(result["message"]["content"], "done")
        self.assertEqual(open_mock.call_count, 2)
        self.assertEqual(open_mock.call_args.args[0].get_header("Connection"), "close")
        sleep_mock.assert_called_once_with(1)

    def test_client_usage_and_latency(self):
        body = {"choices": [{"message": {"role": "assistant", "content": "done"}}],
                "usage": {"prompt_tokens": 4, "total_tokens": 9}}
        with patch("stateful_harness.model_client.urlopen", return_value=io.BytesIO(json.dumps(body).encode())) as urlopen:
            result = ModelClient("http://localhost:8000/v1/", "example").complete([])
        self.assertEqual(urlopen.call_args.args[0].full_url, "http://localhost:8000/v1/chat/completions")
        self.assertEqual(result["usage"], {"prompt_tokens": 4, "completion_tokens": None, "total_tokens": 9})
        self.assertGreaterEqual(result["latency_ms"], 0)
