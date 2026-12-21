"""Shared operation names and canonical parameters for proposal binding."""

CANCEL = "cancel_pending_order"
ADDRESS = "modify_pending_order_address"
ADDRESS_FIELDS = ("address1", "address2", "city", "country", "state", "zip")
REASONS = {"no longer needed", "ordered by mistake"}


def normalize(operation: str, value: str | dict) -> str | dict:
    if operation == CANCEL and isinstance(value, str):
        return " ".join(value.lower().split())
    if (operation == ADDRESS and isinstance(value, dict)
            and value.keys() == set(ADDRESS_FIELDS) and all(isinstance(v, str) for v in value.values())):
        result = {key: value[key].strip() for key in ADDRESS_FIELDS}
        if all(result[key] for key in ADDRESS_FIELDS if key != "address2"):
            return result
    raise ValueError("invalid_operation_parameters")


def normalize_address_patch(value: dict) -> dict:
    if not isinstance(value, dict) or not value or not value.keys() <= set(ADDRESS_FIELDS):
        raise ValueError("invalid_address_patch")
    if any(not isinstance(v, str) or (key != "address2" and not v.strip())
           for key, v in value.items()):
        raise ValueError("invalid_address_patch")
    return {key: value[key].strip() for key in ADDRESS_FIELDS if key in value}


def parameters(value: str | dict) -> dict:
    return {"reason": value} if isinstance(value, str) else value.copy()


def binding(order_id: str, value: str | dict) -> tuple:
    return order_id, tuple(sorted(parameters(value).items()))
