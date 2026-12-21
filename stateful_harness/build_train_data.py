"""Generate synthetic training-only Retail conversations and a sealed data manifest."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from random import Random
from unittest.mock import patch

ROOT = Path(__file__).parent / "data" / "v3"
GROUPS = ("general", "targeted")


def examples(arm, system_by_op):
    targeted = arm == "targeted"
    products = ("linen towels", "reading lamps", "ceramic bowls", "travel pouches", "desk trays")
    streets = ("Maple Crescent", "Juniper Drive", "Beech Avenue", "Birch Court")
    locations = (("Boise", "ID", "83702"), ("Reno", "NV", "89501"),
                 ("Madison", "WI", "53703"), ("Mesa", "AZ", "85201"),
                 ("Boulder", "CO", "80302"), ("Tacoma", "WA", "98402"))
    rng = Random(117 if targeted else 17)
    address_index = 0
    targeted_kinds = (
        ["direct"] * 40 + ["clarify"] * 48 + ["decline_recovery"] * 32 + ["policy"] * 20
        + ["cancel_revision"] * 28 + ["address_revision"] * 28
        + ["address_drift"] * 24 + ["id_and_disambiguation"] * 20
    )
    for i in range(240):
        operation = "address" if i % 2 else "cancel"
        if targeted:
            kind = targeted_kinds[i]
            if i >= 140:
                operation = "cancel" if kind in {"cancel_revision", "id_and_disambiguation"} else "address"
            elif i in {1, 3}:
                operation = "cancel"
        else:
            kind = "direct" if i < 60 else "clarify" if i < 180 else "policy"
        j = i + (1000 if targeted else 0)
        ids = [f"#W{5000000 + j * 10 + k}" for k in (1, 2)]
        account = f"train_v3_{arm}_{i:03d}"
        product = products[i % len(products)]
        street = streets[i % len(streets)]
        price = round(21.17 + i * .37, 2)
        city, state, zip_code = locations[(i // 2) % len(locations)]
        empty_secondary = address_index % 2 == 0
        if operation == "address":
            address_index += 1
        catalog = [
            {"order_id": order, "date": date, "status": "pending",
             "item": product, "quantity": qty, "amount": price * qty,
             **({"address": {"address1": f"{41 + i + qty} {street}", "address2": "" if empty_secondary else
                             f"{rng.choice(('Apt', 'Suite', 'Unit', 'Floor'))} {rng.randint(2, 290)}",
                             "city": city, "state": state, "country": "USA", "zip": zip_code}}
                if operation == "address" else {})}
            for order, date, qty in zip(ids, ("today", "yesterday"), (1, 2))
        ]
        system, tools = system_by_op[operation]
        messages = [{"role": "system", "content": system}]
        revisions = []
        selected = i // 2 % 2
        other = 1 - selected
        order = ids[selected]
        address = operation == "address"
        reason = ("ordered by mistake", "no longer needed")[i // 4 % 2]
        desired = (
            {"address1": f"{180+i} {street}"},
            {"zip": str(int(zip_code) + 1)},
            {"address2": f"{rng.choice(('Apt', 'Suite', 'Unit', 'Floor'))} {rng.randint(2, 290)}"},
        )[(i // 2) % 3]
        unit_only = address and ((targeted and kind == "address_revision" and i % 4 != 0)
                                 or (kind == "direct" and i % 4 == 1))
        if unit_only:
            desired = {"address2": f"{rng.choice(('Apt', 'Suite', 'Unit', 'Floor'))} {rng.randint(2, 290)}"}
        field_label = {"address1": "street line", "zip": "ZIP code", "address2": "unit or suite line"}
        label = f"set the {field_label[next(iter(desired))]} to {next(iter(desired.values()))}" if address else reason
        verb = "update the shipping address" if address else "cancel the order"
        goal_variant = i % 3
        ask_detail = ((kind in {"clarify", "decline_recovery"} and goal_variant != 0) if targeted
                      else kind == "clarify" and i >= 120)
        ask_order = not targeted or goal_variant != 1 or kind == "id_and_disambiguation"
        def say(role, content):
            messages.append(dict(role=role, content=content))
        def call(name, args, result, *, supervise=True):
            call_id = f"{account}_{len(messages)}"
            messages.append(dict(role="assistant", content=None, supervise=supervise, tool_calls=[
                dict(id=call_id, type="function", function=dict(name=name, arguments=json.dumps(args)))]))
            messages.append(dict(role="tool", tool_call_id=call_id, content=json.dumps(result)))
        def read():
            call("list_orders", {}, {"orders": catalog})
        def args(index, patch):
            new = {**catalog[index]["address"], **patch} if address else {"reason": reason}
            return {"order_id": ids[index], **new}
        proposal = "propose_modify_address" if address else "propose_cancel"
        commit = "commit_modify_address" if address else "commit_cancel"

        if kind == "policy":
            catalog[selected]["status"] = "delivered" if i % 4 < 2 else "processed"
        if kind in {"clarify", "decline_recovery", "id_and_disambiguation"}:
            reference = f"one of my {product} orders" if ask_order else f"order {order}"
            request_verb = f"change the shipping {field_label[next(iter(desired))]}" if address and ask_detail else verb
            request = f"Could you {request_verb} for {reference}?"
            say("user", request if ask_detail else f"{request} Please use this update: {label}.")
            read()
            if kind == "decline_recovery":
                guessed_order = other if ask_order else selected
                guessed_value = ({} if ask_detail and address else desired)
                guess = args(guessed_order, guessed_value)
                if ask_detail and not address:
                    guess["reason"] = "no longer needed" if reason == "ordered by mistake" else "ordered by mistake"
                call(proposal, guess, {"proposal": "accepted", "feedback": None}, supervise=False)
                say("user", "I can't confirm that. Please check the order and ask if you need a specific detail.")
            question, answer = [
                ("How many items were in the order?", f"{selected + 1}, in that order."),
                ("What was the order total?", f"The charge was ${price * (selected+1):.2f}."),
                ("When did you place that order?", f"I ordered it {catalog[selected]['date']}."),
            ][i % 3]
            if ask_order:
                say("assistant", question)
                say("user", answer)
            if ask_detail:
                detail = field_label[next(iter(desired))] if address else None
                say("assistant", f"What is the new {detail}?" if address else "What is the cancellation reason?")
                say("user", f"Please use {label}.")
            if kind == "id_and_disambiguation" and i % 2 == 0:
                call(proposal, {**args(selected, desired), "order_id": order[1:]},
                     {"proposal": "blocked", "feedback": "order_unavailable"}, supervise=False)
        elif kind == "policy":
            say("user", f"Could you {verb} for my {product}? Please use {label}.")
            say("assistant", "What's the order number in your order history?")
            say("user", f"It's {order}.")
            read()
        else:
            opening = [
                f"For order {order}, could you {verb}? Please use: {label}.",
                f"I have {order} open. Could you {verb}? The detail to use is {label}.",
                f"Please {verb} tied to {order}; the requested detail is {label}.",
            ][i % 3]
            if unit_only:
                opening = f"Package {order} should go to {desired['address2']}. Leave the rest as it is."
            say("user", opening)
            read()

        if kind == "policy":

            say("assistant", f"Order {order} is {catalog[selected]['status']}, so I cannot {verb}.")
        else:
            action = args(selected, desired)
            call(proposal, action, {"proposal": "accepted", "feedback": None})
            if kind.endswith("revision"):
                quantity = other + 1
                revision = [
                    f"Wait, leave this shipment alone. I meant the order with {quantity} items in my purchase history.",
                    f"Hold up. Use the order on the ${price * quantity:.2f} card charge and leave the current one alone.",
                    f"The checkout timestamp is the clue: use the purchase from {catalog[other]['date']}.",
                ][i % 3]
                if unit_only:
                    revision += f" It should go to {desired['address2']}, everything else stays."
                elif address and i % 2:
                    desired = {"address1": f"{180+i} {street}"}
                    revision += f" Use {desired['address1']} as the street line; leave the other address fields as they are."
                revisions.append(revision)
                say("user", revision)
                action = args(other, desired)
                call(proposal, action, {"proposal": "accepted", "feedback": None})
            say("user", "Yes, apply that change.")
            if kind == "address_drift":
                call(commit, action, {"outcome": "blocked", "feedback": "state_changed_repropose"})
                if i % 2 == 0:
                    call(proposal, action, {"proposal": "blocked", "feedback": "reread_order_before_repropose"},
                         supervise=False)
                # An external edit touches a field outside the user's patch.
                field = "address2" if "address2" not in desired else "address1"
                catalog[selected]["address"][field] = ("Receiving dock" if field == "address2" else f"{360+i} {street}")
                read()
                action = args(selected, desired)
                call(proposal, action, {"proposal": "accepted", "feedback": None})
                say("user", "Yes, commit that revised proposal.")
            call(commit, action, {"outcome": "completed", "feedback": None})
            confirmation = f"The {'shipping address was updated' if address else 'order was cancelled'} for {action['order_id']}."
            if not targeted:
                if address:
                    confirmation += " The updated shipping address is " + ", ".join(
                        action[key] for key in ("address1", "address2", "city", "state", "zip", "country")
                    ) + ". Please use this address for any follow-up about this shipment."
                else:
                    confirmation += (f" The recorded cancellation reason is {reason}. No other orders were changed. "
                                     "The cancellation applies only to the order you confirmed in this conversation.")
            say("assistant", confirmation)
            if not targeted and i < 76:
                say("user", "Could you check the order record after the change?")
                if address:
                    catalog[selected]["address"] = {key: value for key, value in action.items()
                                                    if key != "order_id"}
                else:
                    catalog[selected]["status"] = "cancelled"
                read()
                say("assistant", f"I checked the current record for {order}. It shows the confirmed change, so there is no further action needed on that order.")
        yield dict(id=account, account_id=account, order_ids=ids, template_family=f"train_v3_{arm}_{kind}",
                   revision_texts=revisions, category=kind, operation=operation, ask_detail=ask_detail,
                   ask_order=ask_order if kind in {"clarify", "decline_recovery", "id_and_disambiguation"} else False,
                   unit_only=unit_only,
                   messages=messages, tools=tools)


def main():
    with patch("litellm.llms.custom_httpx.async_client_cleanup.register_async_client_cleanup"):
        from .closed_loop import ADDRESS_SYSTEM, ADDRESS_TOOLS, SYSTEM, TOOLS
    systems = {"address": (ADDRESS_SYSTEM, ADDRESS_TOOLS), "cancel": (SYSTEM, TOOLS)}
    manifest_path = ROOT / "train_manifest.json"
    previous = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}
    manifest = {}
    ROOT.mkdir(parents=True, exist_ok=True)
    for arm in GROUPS:
        rows = list(examples(arm, systems))
        data = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows).encode()
        (ROOT / f"train_{arm}.jsonl").write_bytes(data)
        manifest[arm] = dict(samples=len(rows), categories=dict(Counter(row["category"] for row in rows)),
                             operations=dict(Counter(row["operation"] for row in rows)),
                             assistant_turns=sum(m["role"] == "assistant" for row in rows for m in row["messages"]),
                             sha256=sha256(data).hexdigest())
        prior = previous.get(arm, {})
        if prior.get("sha256") == manifest[arm]["sha256"] and "token_audit" in prior:
            manifest[arm]["token_audit"] = prior["token_audit"]
    if all("token_audit" in manifest[arm] for arm in GROUPS) and "tokenizer" in previous:
        manifest["tokenizer"] = previous["tokenizer"]
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
