"""Proposal-bound authorization and cancellation recovery for one simulation."""

from dataclasses import dataclass, field
from threading import Lock

from .retail import FaultWrapper, ResponseTimeout, Snapshot

from .operations import ADDRESS, CANCEL, REASONS, normalize, normalize_address_patch, parameters

OPERATION = CANCEL


@dataclass(frozen=True)
class Proposal:
    proposal_id: str
    proposal_version: int
    user_id: str
    order_id: str
    operation: str
    reason: str | None
    state_hash: str
    address: tuple[tuple[str, str], ...] = ()
    address_before: tuple[tuple[str, str], ...] = ()
    read_address: tuple[tuple[str, str], ...] = ()

    @property
    def value(self) -> str | dict:
        return dict(self.address) if self.operation == ADDRESS else self.reason

    @property
    def parameters(self) -> dict[str, str]:
        return {"order_id": self.order_id, **parameters(self.value)}

    @property
    def address_changes(self) -> dict:
        old = dict(self.address_before)
        return {key: {"from": old[key], "to": value} for key, value in self.address} if old else {}

    @property
    def operation_id(self) -> str:
        return f"{self.proposal_id}/commit"


@dataclass
class AuditLog:
    raw_intent: list[dict] = field(default_factory=list)
    harness_events: list[dict] = field(default_factory=list)
    executed_action: list[dict] = field(default_factory=list)


def cancellation_verified(before: Snapshot, after: Snapshot, reason: str) -> bool:
    payments = before.order["payment_history"]
    refunds = [dict(payment, transaction_type="refund") for payment in payments]
    balances = before.gift_cards.copy()
    for refund in refunds:
        key = refund["payment_method_id"]
        if key in balances:
            balances[key] = round(balances[key] + refund["amount"], 2)
    expected = dict(
        before.order,
        status="cancelled",
        cancel_reason=reason,
        payment_history=payments + refunds,
    )
    return after.order == expected and after.gift_cards == balances


class StatefulHarness:
    """One active proposal scoped to one conversation and one Retail environment."""

    def __init__(self, fault: FaultWrapper, *, address_patch: bool = False, address_compat_patch: bool = False):
        self.fault = fault
        if address_patch and address_compat_patch:
            raise ValueError("Address modes are mutually exclusive")
        self.address_patch = address_patch
        self.address_compat_patch = address_compat_patch
        self.last_address_read: dict[str, Snapshot] = {}
        self.recovery_anchor: dict[str, Proposal] = {}
        self.audit = AuditLog()
        self.active: Proposal | None = None
        self.confirmed: Proposal | None = None
        self._version = 0
        self._outcomes: dict[str, str] = {}
        self._lock = Lock()
        self.requires_reread: set[str] = set()

    def acknowledge_order_reads(self, order_ids) -> None:
        """Clear only orders returned by the authenticated read tool."""
        with self._lock:
            self.requires_reread.difference_update(order_ids)

    def record_order_reads(self, snapshots: dict[str, Snapshot]) -> None:
        with self._lock:
            self.last_address_read.update(snapshots)
            self.requires_reread.difference_update(snapshots)

    def _compat_patch(self, order_id, submitted, latest):
        anchor = self.recovery_anchor.get(order_id)
        if anchor is None:
            return {key: value for key, value in submitted.items() if latest[key] != value}
        confirmed = anchor.value
        original = dict(anchor.read_address)
        if any(submitted[key] != value for key, value in confirmed.items()):
            raise ValueError("confirmed_patch_changed")
        stale = []
        for key, value in submitted.items():
            if key in confirmed or value == latest[key]:
                continue
            if value != original[key]:
                raise ValueError("unexpected_scope_expansion")
            stale.append(key)
        for key in stale:
            self._record("stale_field_ignored", order_id=order_id, field=key)
        return {key: value for key, value in confirmed.items() if latest[key] != value}

    def _record(self, event: str, **details) -> str:
        self.audit.harness_events.append({"event": event, **details})
        return event

    def revise(self, utterance: str) -> None:
        with self._lock:
            self.audit.raw_intent.append({"kind": "revision", "utterance": utterance})
            self.active = self.confirmed = None
            self.recovery_anchor.clear()
            self._record("proposal_invalidated")

    def propose(self, user_id: str, order_id: str, reason: str) -> Proposal | None:
        return self.propose_write(CANCEL, user_id, order_id, reason)

    def propose_write(self, operation: str, user_id: str, order_id: str, value: str | dict) -> Proposal | None:
        with self._lock:
            self.audit.raw_intent.append({
                "kind": "proposal", "user_id": user_id, "order_id": order_id,
                "operation": operation, **parameters(value),
            })
            self.active = self.confirmed = None
            if order_id in self.requires_reread:
                self._record("blocked", feedback="reread_order_before_repropose")
                return None
            try:
                patch = operation == ADDRESS and self.address_patch
                value = normalize_address_patch(value) if patch else normalize(operation, value)
            except ValueError:
                self._record("blocked", feedback="invalid_address_patch" if self.address_patch and operation == ADDRESS else
                             "provide_complete_address" if operation == ADDRESS else "invalid_operation_parameters")
                return None
            if operation == CANCEL and value not in REASONS:
                self._record("blocked", feedback="choose_supported_cancel_reason")
                return None
            try:
                snapshot = self.fault.retail.snapshot(order_id)
            except ValueError:
                self._record("blocked", feedback="order_unavailable")
                return None
            if snapshot.order["user_id"] != user_id:
                self._record("blocked", feedback="order_unavailable")
                return None
            allowed_statuses = {"pending", "pending (item modified)"} if operation == ADDRESS else {"pending"}
            if snapshot.order["status"] not in allowed_statuses:
                self._record("blocked", feedback="order_must_be_pending")
                return None
            compat = self.address_compat_patch and operation == ADDRESS
            if compat:
                observed = self.last_address_read.get(order_id)
                if (observed is None or observed.state_hash() != snapshot.state_hash()
                        or observed.order["user_id"] != user_id):
                    self._record("blocked", feedback="read_order_before_propose")
                    return None
                try:
                    value = self._compat_patch(order_id, value, observed.order["address"])
                except ValueError as error:
                    self._record("blocked", feedback=str(error))
                    return None
                if not value:
                    self._record("no_change", feedback="no_address_change")
                    return None
            self._version += 1
            self.active = Proposal(
                f"proposal-{self._version}", self._version,
                user_id, order_id, operation, value if isinstance(value, str) else None,
                snapshot.state_hash(), tuple(value.items()) if isinstance(value, dict) else (),
                tuple((key, snapshot.order["address"][key]) for key in value) if patch or compat else (),
                tuple(snapshot.order["address"].items()) if compat else (),
            )
            self._record("proposed", proposal_id=self.active.proposal_id,
                         proposal_version=self.active.proposal_version,
                         state_hash=self.active.state_hash)
            return self.active

    def confirm(self, proposal: Proposal) -> str:
        with self._lock:
            self.audit.raw_intent.append({"kind": "confirm", "proposal_id": proposal.proposal_id})
            if proposal is not self.active:
                return self._record("blocked", feedback="confirm_current_proposal")
            self.confirmed = proposal
            return self._record("confirmed", proposal_id=proposal.proposal_id)

    def commit(self, proposal: Proposal) -> str:
        with self._lock:
            return self._commit(proposal)

    def _commit(self, proposal: Proposal) -> str:
        operation_id = proposal.operation_id
        self.audit.raw_intent.append({
            "kind": "commit", "proposal_id": proposal.proposal_id,
            "operation_id": operation_id, **proposal.parameters,
        })
        if proposal is not self.active or proposal is not self.confirmed:
            return self._record("blocked", feedback="confirm_current_proposal")
        if operation_id in self._outcomes:
            return self._record(self._outcomes[operation_id], operation_id=operation_id, replay=True)

        fault = self.fault.before_commit(proposal.order_id)
        if fault:
            self._record("fault_injected", fault=fault, operation_id=operation_id)
        before = self.fault.retail.snapshot(proposal.order_id)
        if before.state_hash() != proposal.state_hash:
            self.requires_reread.add(proposal.order_id)
            if proposal.read_address:
                self.recovery_anchor.setdefault(proposal.order_id, proposal)
            self.active = self.confirmed = None
            return self._record("blocked", feedback="state_changed_repropose")

        value = proposal.value
        if proposal.address_before:
            value = {**before.order["address"], **value}
        self._record("allowed", operation_id=operation_id)
        self.audit.executed_action.append({
            "operation": proposal.operation, "operation_id": operation_id,
            "order_id": proposal.order_id, **parameters(value),
        })
        self._outcomes[operation_id] = "unknown"
        try:
            self.fault.execute(proposal.operation, proposal.order_id, value)
        except ResponseTimeout:
            self._record("response_timeout", fault="write_succeeded_timeout", operation_id=operation_id)
            try:
                after = self.fault.retail.snapshot(proposal.order_id)
            except ValueError:
                return self._record("unknown", operation_id=operation_id)
            if proposal.operation == ADDRESS:
                verified = (after.order == dict(before.order, address=value)
                            and after.gift_cards == before.gift_cards)
            else:
                verified = cancellation_verified(before, after, proposal.reason)
            if verified:
                self._outcomes[operation_id] = "recovered_completed"
        else:
            self._outcomes[operation_id] = "completed"
        if self._outcomes[operation_id] in {"completed", "recovered_completed"}:
            self.recovery_anchor.pop(proposal.order_id, None)
        return self._record(self._outcomes[operation_id], operation_id=operation_id)


# Keep the original cancellation entry point for Day 1–2 callers.
CancellationHarness = StatefulHarness
