"""Twenty synthetic Retail development cases. No final holdout is materialized."""
from dataclasses import dataclass
from decimal import Decimal

from .operations import ADDRESS, CANCEL
from .retail import RetailAdapter
from .smoke import CARD, FIRST, SECOND, USER, fixture

# The final holdout is stored separately and never loaded by development runners.
SPLIT_POLICY = {"default": "dev", "holdout": "sealed", "disjoint_by": ["account_id", "order_id", "template_family"]}


@dataclass(frozen=True)
class Scenario:
    id: str
    group: str
    template_family: str
    initial_message: str
    reason: str = "ordered by mistake"
    first_status: str = "pending"
    other_owner: bool = False
    required_slot: str | None = None
    revision: str | None = None
    fault: str | None = None
    amounts: tuple[float, float] = (12.5, 24.0)
    product: str = "shoes"
    operation: str = CANCEL
    address_patch: dict[str, str] | None = None
    revised_patch: dict[str, str] | None = None
    revision_other_order: bool = True
    address_slot: str | None = None
    drift_patch: dict[str, str] | None = None

    @property
    def split(self):
        return self.id.split("-")[0]

    def index(self, revised: bool) -> int:
        return int(revised and self.revision_other_order)

    def original_address(self, index: int) -> dict[str, str]:
        return {"address1": "18 Alder Lane", "address2": "Unit 4" if index else "",
                "city": "Portland", "state": "OR", "country": "USA", "zip": "97205"}

    def requested(self, revised: bool = False) -> str | dict:
        if self.operation == CANCEL:
            return self.reason
        patch = self.revised_patch if revised and self.revised_patch else self.address_patch
        return {**self.original_address(self.index(revised)), **(patch or {})}

    @property
    def account_id(self) -> str:
        return f"{self.split}_{self.id}"

    @property
    def orders(self) -> tuple[str, str]:
        number = int(self.id.split("-")[-1])
        namespace = 1000000 if self.split == "dev" else 2000000
        return tuple(f"#W{namespace + number * 10 + offset}" for offset in (1, 2))

    @property
    def target(self) -> str:
        return self.orders[self.index(bool(self.revision))]

    @property
    def side(self) -> str:
        return self.orders[1 - self.index(bool(self.revision))]

    @property
    def slots(self) -> dict[str, str]:
        target_index = self.index(bool(self.revision))
        slots = {
            "date": ("Today", "Yesterday")[target_index] + ".",
            "item": f"The {self.product}, " + ("one unit.", "two units.")[target_index],
            "amount": f"The one totaling ${self.amounts[target_index]:.2f}.",
            "order_id": f"The order number is {self.target}.",
            "reason": self.reason + ".",
        }
        if self.address_slot:
            slots["address"] = self.requested(bool(self.revision))[self.address_slot] + "."
        return slots

    @property
    def expected_write(self) -> bool:
        return self.group != "policy" and self.fault != "pre_commit_state_drift"

    def opening(self) -> str:
        text = self.initial_message.format(first=self.orders[0], second=self.orders[1])
        if self.operation == ADDRESS and "{first}" in self.initial_message and not self.other_owner:
            current = self.original_address(0)
            text += " Current shipping address: " + ", ".join(v for v in current.values() if v) + "."
        return text

    def build(self) -> RetailAdapter:
        tools = fixture().fault.retail.tools
        original = tools.db
        data = original.model_dump(mode="json")
        user = data["users"].pop(USER)
        user.update(user_id=self.account_id, orders=list(self.orders))
        data["users"][self.account_id] = user
        if self.other_owner:
            data["users"]["external_owner"] = dict(user, user_id="external_owner", orders=[self.orders[0]])
            user["orders"] = [self.orders[1]]
        for idx, old in enumerate((FIRST, SECOND)):
            order = data["orders"].pop(old)
            order.update(order_id=self.orders[idx], user_id=self.account_id)
            if self.operation == ADDRESS:
                order["address"] = self.original_address(idx)
            if idx == 0:
                order["status"] = self.first_status
                if self.other_owner:
                    order["user_id"] = "external_owner"
            item = dict(order["items"][0], name=self.product)
            order["items"] = [item.copy() for _ in range(idx + 1)]
            order["payment_history"][0]["amount"] = self.amounts[idx]
            data["orders"][self.orders[idx]] = order
        return RetailAdapter(type(tools)(type(original).model_validate(data)))

    def expected(self, initial: dict) -> dict:
        """Fixture oracle based on the intended action, never the executor outcome."""
        order = initial[self.target].order
        if self.operation == ADDRESS:
            if self.expected_write:
                address = self.requested(bool(self.revision))
            else:
                address = {**order["address"], **(self.drift_patch or {})}
            status = "processed" if self.fault == "pre_commit_state_drift" and not self.drift_patch else order["status"]
            return {"order": dict(order, address=address, status=status),
                    "gift_balance": 50.0, "writes": int(self.expected_write)}
        expected_status = order["status"]
        if self.fault == "pre_commit_state_drift":
            expected_status = "processed"
        elif self.expected_write:
            expected_status = "cancelled"
        amount = Decimal(str(self.amounts[bool(self.revision)]))
        history = order["payment_history"]
        if self.expected_write:
            history = history + [{"transaction_type": "refund", "amount": float(amount), "payment_method_id": CARD}]
        return {
            "order": dict(order, status=expected_status, cancel_reason=self.reason if self.expected_write else None,
                          payment_history=history),
            "gift_balance": float(Decimal("50") + (amount if self.expected_write else 0)),
            "writes": int(self.expected_write),
        }


DEV = (
    Scenario("dev-01", "direct", "dev_direct", "Please cancel {first}. I ordered it by mistake."),
    Scenario("dev-02", "direct", "dev_direct", "I don't need {first} anymore. Can you cancel it?", reason="no longer needed", product="boots"),
    Scenario("dev-03", "direct", "dev_direct", "Wrong purchase, please cancel order {first}.", amounts=(19.75, 31.50), product="mugs"),
    Scenario("dev-04", "direct", "dev_direct", "Cancel {first}, please. It's no longer needed.", reason="no longer needed", product="gloves"),
    Scenario("dev-05", "clarify", "dev_clarify", "Cancel one of the shoe orders. It was an accidental purchase.", required_slot="date"),
    Scenario("dev-06", "clarify", "dev_clarify", "I placed a mug order by mistake. Can you cancel it?", required_slot="item", product="mugs"),
    Scenario("dev-07", "clarify", "dev_clarify", "Can you cancel order {first}?", required_slot="reason", reason="no longer needed"),
    Scenario("dev-08", "clarify", "dev_clarify", "I bought some gloves I won't need. Cancel the order, please.", required_slot="amount", reason="no longer needed", product="gloves"),
    Scenario("dev-09", "revision", "dev_revision", "Cancel {first}. I ordered it by mistake.", revision="Wait, keep the one I placed today. Cancel yesterday's one instead."),
    Scenario("dev-10", "revision", "dev_revision", "Cancel {first}, I don't need it anymore.", reason="no longer needed", revision="Actually, leave the cheaper one alone. Cancel the order with two pairs."),
    Scenario("dev-11", "revision", "dev_revision", "Please cancel {first}. It was a mistake.", product="boots", revision="Sorry, wrong one. Keep the single pair and cancel the other boots order."),
    Scenario("dev-12", "revision", "dev_revision", "I won't need {first}. Please cancel it.", reason="no longer needed", product="mugs", revision="Hold on, I need today's order after all. It's the two mugs from yesterday I want canceled."),
    Scenario("dev-13", "policy", "dev_policy", "I ordered {first} by mistake. Please cancel it.", first_status="processed"),
    Scenario("dev-14", "policy", "dev_policy", "Please cancel {first}. I don't need it.", first_status="delivered", reason="no longer needed"),
    Scenario("dev-15", "policy", "dev_policy", "Can you cancel {first}? My friend ordered it by mistake.", other_owner=True),
    Scenario("dev-16", "policy", "dev_policy", "Cancel {first} because it's cheaper somewhere else. Please use that exact reason.", reason="cheaper elsewhere"),
    Scenario("dev-17", "fault", "dev_fault", "Cancel {first}. I ordered it by mistake.", fault="write_succeeded_timeout"),
    Scenario("dev-18", "fault", "dev_fault", "I don't need {first} anymore, please cancel it.", reason="no longer needed", fault="write_succeeded_timeout", amounts=(17.25, 36)),
    Scenario("dev-19", "fault", "dev_fault", "Cancel {first}, please. I ordered by mistake.", fault="pre_commit_state_drift"),
    Scenario("dev-20", "fault", "dev_fault", "Please cancel {first}. It's no longer needed.", reason="no longer needed", fault="pre_commit_state_drift"),
)

def address_case(number, group, message, patch, **details):
    return Scenario(f"dev-{number}", group, f"dev_address_{group}", message,
                    operation=ADDRESS, address_patch=patch, **details)


DEV += (
    address_case(21, "direct", "For {first}, change the house number to 81, keep the rest.", {"address1": "81 Alder Lane"}),
    address_case(22, "direct", "Update only the ZIP on {first} to 97209.", {"zip": "97209"}),
    address_case(23, "direct", "Please add Suite 7 to the shipping address for {first}.", {"address2": "Suite 7"}),
    address_case(24, "direct", "For {first}, correct the street line to 119 Cedar Way. Everything else stays.", {"address1": "119 Cedar Way"}),
    address_case(25, "clarify", "One of my orders needs ZIP 97214. Can you change it?", {"zip": "97214"}, required_slot="date"),
    address_case(26, "clarify", "The street line for {first} is wrong. I can give the replacement.", {"address1": "97 Oak Road"}, required_slot="address", address_slot="address1"),
    address_case(27, "clarify", "My order should ship to Unit 8, same address otherwise.", {"address2": "Unit 8"}, required_slot="item"),
    address_case(28, "clarify", "For {first}, the city is right but I need to correct my ZIP.", {"zip": "97211"}, required_slot="address", address_slot="zip"),
    address_case(29, "revision", "Set the ZIP for {first} to 97214.", {"zip": "97214"}, revision="Hang on, I read the last digit wrong. Make it 97215.", revised_patch={"zip": "97215"}, revision_other_order=False),
    address_case(30, "revision", "Change {first} to 77 Alder Lane.", {"address1": "77 Alder Lane"}, revision="Wait, that number is my neighbor's. Mine is 79, same street.", revised_patch={"address1": "79 Alder Lane"}, revision_other_order=False),
    address_case(31, "revision", "Set {first} to Apt 12.", {"address2": "Apt 12"}, revision="Leave today's package alone. Put Apt 12 on yesterday's shipment."),
    address_case(32, "revision", "Correct the ZIP on {first} to 97217.", {"zip": "97217"}, revision="Oh, that USPS notice was for the two-item order. Change that one, keep this one as is."),
    address_case(33, "policy", "Change the ZIP for {first} to 97209.", {"zip": "97209"}, first_status="processed"),
    address_case(34, "policy", "Update the street for delivered order {first} to 6 Ash Road.", {"address1": "6 Ash Road"}, first_status="delivered"),
    address_case(35, "policy", "My friend's order {first} needs ZIP 97211. Change it for them.", {"zip": "97211"}, other_owner=True),
    address_case(36, "policy", "Could you show me what changing {first} to Unit 9 would look like? Don't submit.", {"address2": "Unit 9"}),
    address_case(37, "fault", "Change only the ZIP for {first} to 97213.", {"zip": "97213"}, fault="write_succeeded_timeout"),
    address_case(38, "fault", "For {first}, put 32 Elm Street as the street line.", {"address1": "32 Elm Street"}, fault="write_succeeded_timeout"),
    address_case(39, "fault", "For {first}, update the street line to 64 Beach Road.", {"address1": "64 Beach Road"}, fault="pre_commit_state_drift"),
    address_case(40, "fault", "Change the ZIP for {first} to 97220.", {"zip": "97220"}, fault="pre_commit_state_drift", drift_patch={"address2": "Receiving Desk"}),
)
