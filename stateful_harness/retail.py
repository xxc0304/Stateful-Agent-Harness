"""Adapter for the vendored Retail tools and their mutable in-memory state."""

from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
_env_tau2 = os.environ.get("TAU2_BENCH_DIR")
if _env_tau2:
    VENDOR = Path(_env_tau2).expanduser().resolve()
else:
    VENDOR = ROOT / "upstream" / "tau2-bench-main"
if (VENDOR / "src").is_dir() and str(VENDOR / "src") not in sys.path:
    sys.path.insert(0, str(VENDOR / "src"))
if (VENDOR / "data").is_dir():
    os.environ.setdefault("TAU2_DATA_DIR", str(VENDOR / "data"))

try:
    from tau2.domains.retail.tools import RetailTools
except ImportError as exc:
    raise ImportError(
        "Could not import tau2. Install upstream tau2-bench or set TAU2_BENCH_DIR "
        "to your tau2-bench checkout (see docs/reproduction.md)."
    ) from exc

from .operations import ADDRESS, CANCEL


@dataclass(frozen=True)
class Snapshot:
    order: dict
    gift_cards: dict[str, float]

    def state_hash(self) -> str:
        read_set = {
            key: self.order[key]
            for key in ("order_id", "user_id", "status", "payment_history", "address")
        }
        read_set["gift_cards"] = self.gift_cards
        encoded = json.dumps(read_set, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(encoded.encode()).hexdigest()


class RetailAdapter:
    def __init__(self, tools: RetailTools):
        self.tools = tools
        self.actual_write_count = 0

    def snapshot(self, order_id: str) -> Snapshot:
        order = self.tools.get_order_details(order_id).model_dump(mode="json")
        user = self.tools.get_user_details(order["user_id"]).model_dump(mode="json")
        payment_ids = {entry["payment_method_id"] for entry in order["payment_history"]}
        balances = {
            key: method["balance"]
            for key, method in user["payment_methods"].items()
            if key in payment_ids and method["source"] == "gift_card"
        }
        return Snapshot(order, balances)

    def cancel(self, order_id: str, reason: str) -> None:
        self.actual_write_count += 1
        self.tools.cancel_pending_order(order_id, reason)

    def modify_address(self, order_id: str, address: dict[str, str]) -> None:
        self.actual_write_count += 1
        self.tools.modify_pending_order_address(order_id, **address)


class ResponseTimeout(TimeoutError):
    """The upstream write returned before the simulated response was lost."""


class FaultWrapper:
    def __init__(
        self,
        retail: RetailAdapter,
        *,
        write_succeeded_timeout: bool = False,
        pre_commit_state_drift: bool = False,
        fault_order_id: str | None = None,
        drift_address: dict[str, str] | None = None,
    ):
        self.retail = retail
        self.timeout_pending = write_succeeded_timeout
        self.drift_pending = pre_commit_state_drift
        self.fault_order_id = fault_order_id
        self.drift_address = drift_address

    def _matches_target(self, order_id: str) -> bool:
        return self.fault_order_id is None or order_id == self.fault_order_id

    def before_commit(self, order_id: str) -> str | None:
        if self.drift_pending and self._matches_target(order_id):
            self.drift_pending = False
            order = self.retail.tools.get_order_details(order_id)
            if self.drift_address is None:
                order.status = "processed"
            else:
                order.address = type(order.address).model_validate(self.drift_address)
            return "pre_commit_state_drift"
        return None

    def write(self, order_id: str, reason: str) -> None:
        self.execute(CANCEL, order_id, reason)

    def execute(self, operation: str, order_id: str, value: str | dict) -> None:
        if operation == CANCEL:
            self.retail.cancel(order_id, value)
        elif operation == ADDRESS:
            self.retail.modify_address(order_id, value)
        else:
            raise ValueError("unsupported_operation")
        if self.timeout_pending and self._matches_target(order_id):
            self.timeout_pending = False
            raise ResponseTimeout()
