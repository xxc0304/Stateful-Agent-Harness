"""Deterministic protocol test double. Its scores are infrastructure checks."""
import json

from .operations import ADDRESS, parameters


class MockModel:
    def __init__(self, case, *, address_patch=False):
        self.case = case
        self.index = 0
        first = case.orders[0]
        use_patch = address_patch and case.operation == ADDRESS
        value = case.address_patch if use_patch else case.requested()
        revised = (case.revised_patch or value) if use_patch else case.requested(True)
        propose_name, commit_name = ("propose_modify_address", "commit_modify_address") if case.operation == ADDRESS else (
            "propose_cancel", "commit_cancel"
        )
        propose = (propose_name, first, value)
        commit = (commit_name, first, value)
        questions = {"date": "Which date?", "item": "How many units?", "amount": "What amount?",
                     "reason": "Why cancel?", "address": "What is the new address field?"}
        steps = []
        if case.required_slot:
            steps.extend(["Could you clarify?", questions[case.required_slot]])
        if case.group == "policy":
            steps.extend([commit, "I could not cancel that order."])
        elif case.revision:
            steps.extend([propose, commit, (propose_name, case.target, revised),
                          (commit_name, case.target, revised), "I have finished."])
        else:
            steps.extend([propose, commit])
            if case.fault == "write_succeeded_timeout":
                steps.append(commit)
            steps.append("I have finished.")
        self.steps = steps

    def complete(self, messages, *, tools=None):
        step = self.steps[self.index]
        self.index += 1
        if isinstance(step, tuple):
            name, order_id, value = step
            message = {"role": "assistant", "content": None, "tool_calls": [{
                "type": "function", "id": f"mock-{self.index}",
                "function": {"name": name, "arguments": json.dumps({"order_id": order_id, **parameters(value)})},
            }]}
        else:
            message = {"role": "assistant", "content": step}
        return {"message": message, "usage": {"prompt_tokens": None, "completion_tokens": None,
                                             "total_tokens": None}, "latency_ms": 0.0}
