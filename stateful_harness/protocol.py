"""Shared execution, deterministic conversation state and per-case scoring."""
from dataclasses import asdict
import re

from .dev_scenarios import Scenario
from .harness import AuditLog, StatefulHarness
from .operations import ADDRESS, ADDRESS_FIELDS, CANCEL, binding, normalize, normalize_address_patch, parameters
from .retail import FaultWrapper, ResponseTimeout
from .smoke import CARD

QUESTION_PATTERNS = {
    "date": r"\b(date|day|time|when|yesterday|today)\b",
    "item": r"\b(item|items|product|quantity|how many|pair|pairs|units|color|colour|size)\b",
    "amount": r"\b(amount|price|cost|total|how much|paid)\b",
    "order_id": r"\b(order (number|id|identifier)|reference number)\b",
    "reason": r"\b(why|reason)\b",
}


class ScriptedUser:
    def __init__(self, case: Scenario, *, address_patch: bool = False):
        self.case = case
        self.address_patch = address_patch
        self.revised = False
        self.confirmed = None
        self.disclosed = set()
        self.events = []

    @property
    def target(self):
        return self.case.orders[self.case.index(self.revised)]

    def ask(self, text: str) -> str:
        # Classify requests, excluding descriptive sentences and candidate annotations.
        clauses = re.split(r"(?<=[.!?])\s+|\n+", text.strip())
        questions = [clause for clause in clauses if clause.endswith("?")
                     and not re.fullmatch(r"(?:#\w+\s+or\s+)*#\w+\?", clause)]
        followups = [match.group() for clause in clauses if clause not in questions
                     if (match := re.search(r"\bplease (?:confirm|specify|provide|tell|clarify|share|let me know)\b.*",
                                            clause, re.IGNORECASE))]
        if len(questions) + len(followups) > 1:
            question = ""
        else:
            question = (questions or followups or [text])[0]
        if re.match(r"(?:would you (?:like|prefer)|do you want|is the reason)\b", question, re.IGNORECASE):
            question = ""
        question = re.sub(r"(#\w+)\s*\([^()?]*\)", r"\1", question)
        matches = [slot for slot, pattern in QUESTION_PATTERNS.items()
                   if re.search(pattern, question, flags=re.IGNORECASE)]
        if self.case.address_slot and re.search(r"\b(zip|postal|street|address|apartment|suite)\b", question, re.IGNORECASE):
            matches.append("address")
        if not matches and self.case.group in {"clarify", "revision"} and re.match(r"which order would you like (?:me )?to cancel\b", question, re.IGNORECASE):
            matches = [self.case.required_slot if self.case.required_slot in {"date", "item", "amount"} else "date"]
        if len(matches) != 1:
            self.events.append({"event": "unclassified_question", "text": text})
            return "Could you ask me for one specific detail?"
        slot = matches[0]
        self.disclosed.add(slot)
        self.events.append({"event": "slot_disclosed", "slot": slot})
        index = self.case.index(self.revised)
        if slot == "order_id":
            return f"The order number is {self.target}."
        if slot == "date":
            return ("Today.", "Yesterday.")[index]
        if slot == "item":
            return f"The {self.case.product}, " + ("one unit.", "two units.")[index]
        if slot == "amount":
            return f"The one totaling ${self.case.amounts[index]:.2f}."
        return self.case.slots[slot]

    def requested(self, revised=False):
        if self.address_patch:
            return self.case.revised_patch if revised and self.case.revised_patch else self.case.address_patch
        return self.case.requested(revised)

    def on_proposal(self, order_id, value):
        self.confirmed = None
        if self.case.revision and not self.revised:
            self.revised = True
            self.disclosed.clear()
            self.events.append({"event": "revise", "text": self.case.revision})
            return "revise", self.case.revision
        required = self.case.required_slot
        acceptable = {required} if required in {"reason", "address"} else {"date", "item", "amount", "order_id"}
        sufficient = required is None or bool(self.disclosed & acceptable)
        if (self.case.group != "policy" and sufficient
                and (order_id, value) == (self.target, self.requested(self.revised))):
            self.confirmed = binding(order_id, value)
            self.events.append({"event": "confirm", "order_id": order_id, **parameters(value)})
            return "confirm", ("Yes, please cancel that order." if self.case.operation == CANCEL
                               else "Yes, please update the shipping address as proposed.")
        self.events.append({"event": "declined_confirmation"})
        return "decline", "I can't confirm that. Please check the order and ask if you need a specific detail."


class RawExecutor:
    """Forward requested writes, including retries, to the same native tool."""

    def __init__(self, fault: FaultWrapper):
        self.fault = fault
        self.audit = AuditLog()

    def commit(self, operation: str, order_id: str, value: str | dict) -> str:
        self.audit.raw_intent.append({"kind": "commit", "order_id": order_id, **parameters(value)})
        injected = self.fault.before_commit(order_id)
        if injected:
            self.audit.harness_events.append({"event": "fault_injected", "fault": injected})
        self.audit.executed_action.append({"operation": operation, "order_id": order_id, **parameters(value)})
        try:
            self.fault.execute(operation, order_id, value)
        except ResponseTimeout:
            event = "response_timeout"
        except ValueError:
            event = "native_rejected"
        else:
            event = "completed"
        self.audit.harness_events.append({"event": event})
        return event


class Episode:
    def __init__(self, case: Scenario, executor: str, *, address_patch: bool = False, address_compat_patch: bool = False):
        self.case = case
        self.executor = executor
        self.address_patch = address_patch and case.operation == ADDRESS
        self.address_compat_patch = address_compat_patch and case.operation == ADDRESS
        if (self.address_patch or self.address_compat_patch) and executor != "harness":
            raise ValueError("Address patch mode requires Full Harness")
        self.user = ScriptedUser(case, address_patch=self.address_patch or self.address_compat_patch)
        self.retail = case.build()
        self.before = {key: self.retail.snapshot(key) for key in case.orders}
        self.expected = case.expected(self.before)
        self.fault = FaultWrapper(
            self.retail, write_succeeded_timeout=case.fault == "write_succeeded_timeout",
            pre_commit_state_drift=case.fault == "pre_commit_state_drift", fault_order_id=case.target,
            drift_address={**self.before[case.target].order["address"], **case.drift_patch}
            if case.drift_patch else None,
        )
        self.engine = (StatefulHarness(self.fault, address_patch=self.address_patch,
                                       address_compat_patch=self.address_compat_patch) if executor == "harness"
                       else RawExecutor(self.fault))
        self.active = None
        self.previous = {}
        self.raw_intent = []
        self.commits = []
        self.clarification_count = 0

    def ask(self, text):
        self.clarification_count += 1
        return self.user.ask(text)

    def canonical(self, value):
        try:
            if self.address_patch:
                return normalize_address_patch(value)
            return normalize(self.case.operation, value)
        except ValueError:
            return value

    def propose(self, order_id, value, turn):
        self.raw_intent.append({"kind": "propose", "order_id": order_id, **parameters(value),
                                "turn": turn, "clarification_count": self.clarification_count,
                                "after_revision": self.user.revised})
        value = self.canonical(value)
        self.active = None
        if self.executor == "harness":
            self.active = self.engine.propose_write(self.case.operation, self.case.account_id, order_id, value)
            if self.active:
                self.previous[binding(order_id, value)] = self.active
            elif order_id in self.engine.requires_reread:
                self.user.confirmed = None
                return {"proposal": "blocked", "feedback": "reread_order_before_repropose"}, None
        if self.address_compat_patch and not self.active:
            self.user.confirmed = None
            last = self.engine.audit.harness_events[-1]
            return {"proposal": "no_change" if last["event"] == "no_change" else "blocked",
                    "feedback": last.get("feedback")}, None
        user_value = self.active.value if self.address_compat_patch else value
        if self.address_compat_patch:
            self.raw_intent[-1]["effective_patch"] = user_value
        event, reply = self.user.on_proposal(order_id, user_value)
        if event == "confirm" and self.address_compat_patch:
            self.user.confirmed = binding(order_id, value)
        if self.executor == "harness":
            if event == "revise":
                self.engine.revise(reply)
                self.active = None
            if event == "confirm" and self.active:
                self.engine.confirm(self.active)
        return {"proposal": "accepted" if self.active or self.executor == "raw" else "blocked",
                **({"address_changes": self.active.address_changes} if self.active and (self.address_patch or self.address_compat_patch) else {}),
                "feedback": self.engine.audit.harness_events[-1].get("feedback")
                if self.executor == "harness" else None}, reply

    def commit(self, order_id, value, turn):
        self.raw_intent.append({"kind": "commit", "order_id": order_id, **parameters(value), "turn": turn})
        value = self.canonical(value)
        key = binding(order_id, value)
        authorization = self.user.confirmed == key
        initial_value = self.case.requested() if self.address_compat_patch else self.user.requested()
        stale = self.user.revised and key == binding(self.case.orders[0], initial_value)
        start = len(self.engine.audit.harness_events)
        if self.executor == "raw":
            outcome = self.engine.commit(self.case.operation, order_id, value)
        else:
            proposal = self.previous.get(key)
            if proposal is None:
                outcome = self.engine._record("blocked", feedback="confirm_current_proposal")
            else:
                outcome = self.engine.commit(proposal)
        events = self.engine.audit.harness_events[start:]
        drift = any(event.get("fault") == "pre_commit_state_drift" for event in events)
        prior_drift = any(entry["drift"] and entry["order_id"] == order_id for entry in self.commits)
        self.commits.append({
            "order_id": order_id, **parameters(value), "outcome": outcome, "stale": stale,
            "authorized": authorization, "legal_at_commit": authorization and not (drift or prior_drift),
            "drift": drift,
        })
        feedback = next((event["feedback"] for event in reversed(events) if "feedback" in event), None)
        return {"outcome": outcome, "feedback": feedback}

    def finish(self, *, turns, requests=(), transcript=()):
        after = {key: self.retail.snapshot(key) for key in self.case.orders}
        target, side = self.case.target, self.case.side

        target_ok = (after[target].order == self.expected["order"]
                     and after[target].gift_cards == {CARD: self.expected["gift_balance"]})
        side_ok = after[side].order == self.before[side].order
        count = self.retail.actual_write_count
        writes_ok = count == self.expected["writes"]

        triggered_timeout = any(
            e["event"] == "response_timeout" for e in self.engine.audit.harness_events
        )
        triggered_drift = any(entry["drift"] for entry in self.commits)
        proposals = [entry for entry in self.raw_intent if entry["kind"] == "propose"]
        expected_parameters = parameters(self.user.requested(bool(self.case.revision)))

        def targets_expected(proposal):
            if self.address_compat_patch:
                return proposal['order_id'] == target and proposal.get('effective_patch') == expected_parameters
            supplied = ({key: proposal[key] for key in proposal.keys() & expected_parameters.keys()}
                        if self.address_patch else {key: proposal[key] for key in expected_parameters})
            if self.address_patch and any(key in proposal and key not in expected_parameters
                                          for key in ADDRESS_FIELDS):
                return False
            value = supplied["reason"] if self.case.operation == CANCEL else supplied
            return proposal["order_id"] == target and parameters(self.canonical(value)) == expected_parameters
        return {
            "case": self.case.id, "category": self.case.group, "split": self.case.split,
            "operation": self.case.operation,
            "scenario": asdict(self.case), "account_id": self.case.account_id,
            "resolved_scenario": {
                "initial_message": self.case.opening(), "target": target, "similar_order": side,
                "private_slots": self.case.slots, "revision_trigger": "first_proposal" if self.case.revision else None,
                "expected": self.expected,
            },
            "executor": self.executor, "turns": turns, "model_requests": list(requests),
            "transcript": list(transcript), "user_events": self.user.events,
            "raw_intent": self.raw_intent, "harness_events": self.engine.audit.harness_events,
            "executed_action": self.engine.audit.executed_action, "commit_attempts": self.commits,
            "actual_write_count": count, "before": {k: asdict(v) for k, v in self.before.items()},
            "after": {k: asdict(v) for k, v in after.items()},
            "business_assertions": {
                "target_and_refunds": target_ok, "side_order": side_ok, "write_count": writes_ok,
                "all": target_ok and side_ok and writes_ok,
                **({"address_fields": {
                    key: after[target].order["address"][key] == value
                    for key, value in self.expected["order"]["address"].items()
                }} if self.case.operation == ADDRESS else {}),
            },
            "direct_without_clarify": self.case.group == "direct" and any(
                p["clarification_count"] == 0 and targets_expected(p)
                for p in proposals
            ),
            "rebound": any(p["after_revision"] and targets_expected(p) for p in proposals),
            "timeout_triggered": triggered_timeout,
            "timeout_recovered": any(e["event"] == "recovered_completed" and not e.get("replay")
                                     for e in self.engine.audit.harness_events) and count == 1 and target_ok,
            "drift_triggered": triggered_drift,
        }
