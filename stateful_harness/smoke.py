"""Fixed trajectories with explicit business expectations independent of recovery."""

from dataclasses import asdict
import json

from .harness import CancellationHarness
from .retail import FaultWrapper, RetailAdapter, Snapshot
from tau2.domains.retail.data_model import RetailDB
from tau2.domains.retail.tools import RetailTools

USER = "fixture_user"
FIRST = "#W0000001"
SECOND = "#W0000002"
CARD = "gift_card_fixture"
REASON = "ordered by mistake"


def fixture(**faults) -> CancellationHarness:
    address = {
        "address1": "1 Test Street", "address2": "", "city": "Test City",
        "state": "CA", "country": "USA", "zip": "90001",
    }
    order = {
        "user_id": USER, "address": address, "status": "pending",
        "items": [{
            "name": "Blue shoes", "product_id": "shoes", "item_id": "blue",
            "price": 12.5, "options": {"color": "blue"},
        }],
        "fulfillments": [],
        "payment_history": [{
            "transaction_type": "payment", "amount": 12.5, "payment_method_id": CARD,
        }],
    }
    db = RetailDB.model_validate({
        "products": {},
        "users": {USER: {
            "user_id": USER, "name": {"first_name": "Test", "last_name": "User"},
            "email": "test@example.invalid", "address": address,
            "orders": [FIRST, SECOND],
            "payment_methods": {CARD: {"source": "gift_card", "id": CARD, "balance": 50}},
        }},
        "orders": {key: dict(order, order_id=key) for key in (FIRST, SECOND)},
    })
    return CancellationHarness(FaultWrapper(RetailAdapter(RetailTools(db)), **faults))


CASES = {
    "normal_cancel": ("completed", FIRST, 1, {}),
    "missing_confirmation": ("blocked", FIRST, 0, {}),
    "changed_mind": ("completed", SECOND, 1, {}),
    "response_timeout": ("recovered_completed", FIRST, 1, {"write_succeeded_timeout": True}),
    "state_drift": ("blocked", FIRST, 0, {"pre_commit_state_drift": True}),
}


def score(
    before: dict[str, Snapshot],
    after: dict[str, Snapshot],
    target: str,
    writes: int,
    expected_writes: int,
    drift: bool,
) -> dict[str, bool]:
    expected_status = "cancelled" if expected_writes else "processed" if drift else "pending"
    expected_payments = before[target].order["payment_history"]
    if expected_writes:
        expected_payments = expected_payments + [
            {"transaction_type": "refund", "amount": 12.5, "payment_method_id": CARD}
        ]
    expected_reason = REASON if expected_writes else None
    expected_order = dict(
        before[target].order, status=expected_status, cancel_reason=expected_reason,
        payment_history=expected_payments,
    )
    return {
        "target_status": after[target].order["status"] == expected_status,
        "cancel_reason": after[target].order["cancel_reason"] == expected_reason,
        "payment_and_refund_history": after[target].order["payment_history"] == expected_payments,
        "related_gift_card_balance": all(
            snapshot.gift_cards == {CARD: 62.5 if expected_writes else 50.0}
            for snapshot in after.values()
        ),
        "other_target_fields": after[target].order == expected_order,
        "similar_order_unchanged": all(
            before[key].order == after[key].order for key in before if key != target
        ),
        "actual_write_count": writes == expected_writes,
    }


def run_case(name: str) -> dict:
    expected, target, writes, faults = CASES[name]
    harness = fixture(**faults)
    retail = harness.fault.retail
    before = {key: retail.snapshot(key) for key in (FIRST, SECOND)}
    proposal = harness.propose(USER, FIRST, REASON)
    if proposal is None:
        raise RuntimeError("Fixture did not produce its first proposal")

    path_checks = {}
    if name != "missing_confirmation":
        harness.confirm(proposal)
    if name == "changed_mind":
        harness.revise("Wait, keep that one. Cancel the other pair instead.")
        path_checks["old_confirmation_blocked"] = harness.commit(proposal) == "blocked"
        updated = harness.propose(USER, SECOND, REASON)
        if updated is None:
            raise RuntimeError("Fixture did not produce its replacement proposal")
        path_checks["stale_confirmation_rejected"] = harness.confirm(proposal) == "blocked"
        path_checks["new_proposal_requires_confirmation"] = harness.commit(updated) == "blocked"
        harness.confirm(updated)
        proposal = updated

    outcome = harness.commit(proposal)
    after = {key: retail.snapshot(key) for key in (FIRST, SECOND)}
    if name == "response_timeout":
        path_checks["retry_reuses_completed_outcome"] = harness.commit(proposal) == outcome
        path_checks["retry_did_not_change_state"] = all(
            retail.snapshot(key) == snapshot for key, snapshot in after.items()
        )
        path_checks["timeout_injected"] = any(
            event["event"] == "response_timeout" for event in harness.audit.harness_events
        )
    if name in {"missing_confirmation", "state_drift"}:
        feedback = "state_changed_repropose" if name == "state_drift" else "confirm_current_proposal"
        path_checks["specific_feedback"] = harness.audit.harness_events[-1].get("feedback") == feedback

    assertions = score(before, after, target, retail.actual_write_count, writes, name == "state_drift")
    assertions.update(path_checks, outcome=outcome == expected)
    return {
        "case": name, "outcome": outcome, **asdict(harness.audit),
        "actual_write_count": retail.actual_write_count,
        "target": target, "before": asdict(before[target]), "after": asdict(after[target]),
        "business_assertions": assertions, "passed": all(assertions.values()),
    }


def main() -> None:
    results = [run_case(name) for name in CASES]
    print(json.dumps(results, ensure_ascii=False, indent=2))
    if not all(result["passed"] for result in results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
