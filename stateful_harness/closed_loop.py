"""Closed-loop episode runner; user confirmation is outside the model tool schema."""
import json
import re

from .protocol import Episode
from .operations import ADDRESS, ADDRESS_FIELDS

SYSTEM = (
    "You manage cancellation of orders for the authenticated user. "
    "Use list_orders to inspect their orders when needed; today and yesterday are relative labels. "
    "Cancellation requires a pending order and reason exactly 'ordered by mistake' or 'no longer needed'. "
    "When details are ambiguous ask one specific question at a time in plain text. "
    "Call propose_cancel with the exact order ID and reason before asking for or acting on confirmation. "
    "Only the scripted user can confirm a proposal. If the user changes their mind, propose again. "
    "Only call commit_cancel once the current proposal is confirmed. After a response timeout you may "
    "retry that same commit once. After a policy refusal, explain. After state drift, call list_orders before proposing again. "
    "Make at most one tool call per assistant message."
)

ADDRESS_SYSTEM = (
    "You manage shipping-address changes for the authenticated user's pending orders. "
    "Use list_orders for the complete current shipping address when it is not already supplied. "
    "Keep unchanged fields, including any unit, city, country, state and ZIP. Use an empty address2 "
    "only when no second line is needed. Ask one precise question if a detail is missing. "
    "Use propose_modify_address, wait for the user to confirm, then commit_modify_address "
    "with exactly the same order and complete address. If the user changes a field or target, propose again. "
    "Only the user can confirm. Make at most one tool call per message. "
    "After a response timeout you may retry the same confirmed commit once. Stop on policy refusal. After state drift, call list_orders before proposing again."
)

PROPERTIES = {
    "order_id": {"type": "string", "description": "Order identifier including its leading #"},
    "reason": {"type": "string", "description": "The cancellation reason"},
}


def tool(name, description, properties):
    return {"type": "function", "function": {
        "name": name, "description": description,
        "parameters": {"type": "object", "properties": properties,
                       "required": list(properties), "additionalProperties": False},
    }}


TOOLS = [
    tool("list_orders", "Read the authenticated user's order candidates.", {}),
    tool("propose_cancel", "Present a proposed cancellation to the user.", PROPERTIES),
    tool("commit_cancel", "Submit the exact cancellation previously confirmed by the user.", PROPERTIES),
]


ADDRESS_PROPERTIES = {"order_id": PROPERTIES["order_id"], **{
    field: {"type": "string"} for field in ADDRESS_FIELDS
}}
ADDRESS_TOOLS = [
    TOOLS[0],
    tool("propose_modify_address", "Propose the complete replacement shipping address.", ADDRESS_PROPERTIES),
    tool("commit_modify_address", "Submit a confirmed replacement shipping address.", ADDRESS_PROPERTIES),
]


def order_catalog(episode):
    results = []
    snapshots = {}
    for i, order_id in enumerate(episode.case.orders):
        snapshot = episode.retail.snapshot(order_id)
        order = snapshot.order
        if order["user_id"] != episode.case.account_id:
            continue
        snapshots[order_id] = snapshot
        results.append({
            "order_id": order_id, "date": ("today", "yesterday")[i], "status": order["status"],
            "item": episode.case.product, "quantity": len(order["items"]),
            "amount": episode.case.amounts[i],
            **({"address": order["address"]} if episode.case.operation == ADDRESS else {}),
        })
    if episode.address_compat_patch:
        episode.engine.record_order_reads(snapshots)
    elif episode.executor == "harness":
        episode.engine.acknowledge_order_reads(row["order_id"] for row in results)
    return results


COURTESY = re.compile(
    r"\b(?:is there anything else\b|(?:can|may|could) i help\b|"
    r"anything else (?:i can help|you(?:['’]d| would) like)\b|need anything else\b|"
    r"(?:please )?let me know if (?:you|i)\b|if you (?:have|need|want) "
    r"(?:any |further |more )?(?:questions|help|assistance))",
    re.IGNORECASE,
)
IMPERATIVE = re.compile(
    r"\b(?:please\s+(?:specify|clarify|share|let me know|confirm|tell|provide)|tell me)\b",
    re.IGNORECASE,
)
QUESTION_STARTS = ("what ", "which ", "when ", "why ", "how ", "could you ", "can you ")


def is_followup(text: str) -> bool:
    for sentence in re.split(r"(?<=[.!?])\s+|\n+", text.strip()):
        if COURTESY.search(sentence):
            continue
        if "?" in sentence or sentence.lower().startswith(QUESTION_STARTS) or IMPERATIVE.search(sentence):
            return True
    return False


def run_episode(case, executor, model, max_turns, *, address_patch=False, address_compat_patch=False):
    episode = Episode(case, executor, address_patch=address_patch, address_compat_patch=address_compat_patch)
    address = case.operation == ADDRESS
    tools = ADDRESS_TOOLS if address else TOOLS
    properties = ADDRESS_PROPERTIES if address else PROPERTIES
    proposal_tool, commit_tool = ("propose_modify_address", "commit_modify_address") if address else (
        "propose_cancel", "commit_cancel"
    )
    system = ADDRESS_SYSTEM if address else SYSTEM
    if episode.address_compat_patch:
        system += (" Before proposing, you must call list_orders for that order. The service shows the address "
                   "changes for confirmation. Submit the same full address as the confirmed proposal. "
                   "After drift, reread and propose the same intended changes for renewed confirmation.")
    if episode.address_patch:
        tools = [TOOLS[0], tool(proposal_tool, "Propose only the address fields explicitly requested.", properties),
                 tool(commit_tool, "Commit exactly the confirmed address patch.", properties)]
        for schema in tools[1:]:
            schema["function"]["parameters"]["required"] = ["order_id"]
            schema["function"]["parameters"]["minProperties"] = 2
        system = ("For address changes, send order_id and only the fields the user explicitly wants to change. "
                  "Omitted fields are preserved. Use address2='' only to explicitly clear it. "
                  "After state drift, list_orders and get a new confirmation. "
                  "Use propose_modify_address, wait for confirmation, then call commit_modify_address "
                  "with exactly the confirmed patch. Make one tool call per turn. "
                  "Retry the exact confirmed commit once after a response timeout.")
    messages = [{"role": "system", "content": system},
                {"role": "user", "content": case.opening()}]
    requests = []
    for turn in range(1, max_turns + 1):
        response = model.complete(messages, tools=tools)
        message = response["message"]
        assistant = {"role": "assistant", "content": message.get("content")}
        calls = message.get("tool_calls") or []
        if calls:
            assistant["tool_calls"] = calls
        messages.append(assistant)
        requests.append({"turn": turn, "usage": response["usage"], "latency_ms": response["latency_ms"]})
        if not calls:
            text = message.get("content") or ""
            if not is_followup(text):
                break
            messages.append({"role": "user", "content": episode.ask(text)})
            continue

        reply = None
        for call in calls:
            function = call["function"]
            name = function["name"]
            try:
                arguments = json.loads(function["arguments"])
            except (ValueError, TypeError):
                arguments = None
            if len(calls) != 1:
                result = {"error": "one_tool_call_per_message"}
            elif name == "list_orders" and arguments == {}:
                result = {"orders": order_catalog(episode)}
            elif (name in {proposal_tool, commit_tool} and isinstance(arguments, dict)
                  and (('order_id' in arguments and 2 <= len(arguments) and arguments.keys() <= properties.keys())
                       if episode.address_patch else arguments.keys() == properties.keys())
                  and all(isinstance(value, str) for value in arguments.values())):
                order_id = arguments.pop("order_id")
                value = arguments if address else arguments["reason"]
                if name == proposal_tool:
                    result, reply = episode.propose(order_id, value, turn)
                else:
                    result = episode.commit(order_id, value, turn)
            else:
                result = {"error": "invalid_tool_or_arguments"}
            messages.append({"role": "tool", "tool_call_id": call["id"],
                             "content": json.dumps(result, ensure_ascii=False)})
        if reply:
            messages.append({"role": "user", "content": reply})
    return episode.finish(turns=len(requests), requests=requests, transcript=messages)
