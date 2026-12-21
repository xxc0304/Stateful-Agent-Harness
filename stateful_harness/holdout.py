"""Load and check the sealed data without executing any episode."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

from .dev_scenarios import DEV, Scenario
from .operations import ADDRESS, ADDRESS_FIELDS, CANCEL

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "holdout_scenarios.json"
MANIFEST = ROOT / "holdout_manifest.json"
GROUPS = {"direct", "clarify", "revision", "policy", "fault"}


def describe(content: bytes, cases: tuple[Scenario, ...]) -> dict:
    return {
        "split": "holdout", "status": "sealed", "file": DATA.name,
        "sha256": hashlib.sha256(content).hexdigest(), "total": len(cases),
        "operations": {
            operation: {"total": sum(case.operation == operation for case in cases),
                        "categories": dict(sorted(Counter(case.group for case in cases
                                                          if case.operation == operation).items()))}
            for operation in (CANCEL, ADDRESS)
        },
    }


def _unique(values, expected, label):
    materialized = set(values)
    if len(materialized) != expected:
        raise ValueError(f"Duplicate {label} within split")
    return materialized


def validate_isolation(dev: tuple[Scenario, ...], holdout: tuple[Scenario, ...]) -> None:
    if any(case.split != "dev" for case in dev) or any(case.split != "holdout" for case in holdout):
        raise ValueError("Incorrect split membership")

    for label, ids, multiplier in (
        ("case ID", lambda cases: (c.id for c in cases), 1),
        ("account ID", lambda cases: (c.account_id for c in cases), 1),
        ("order ID", lambda cases: (order for c in cases for order in c.orders), 2),
    ):
        if _unique(ids(dev), multiplier * len(dev), label) & _unique(ids(holdout), multiplier * len(holdout), label):
            raise ValueError(f"Leaked {label} across dev and holdout")
    dev_families = {c.template_family for c in dev}
    holdout_families = {c.template_family for c in holdout}
    if not all(dev_families | holdout_families) or dev_families & holdout_families:
        raise ValueError("Missing or leaked template family")

    def ambiguous_texts(cases):
        return {
            re.sub(r"[^\w]+", " ", text.casefold()).strip()
            for c in cases if c.group in {"clarify", "revision"}
            for text in (c.initial_message, c.revision) if text
        }

    if ambiguous_texts(dev) & ambiguous_texts(holdout):
        raise ValueError("Duplicate clarification or revision text across splits")
    for operation in (CANCEL, ADDRESS):
        counts = Counter(c.group for c in holdout if c.operation == operation)
        if set(counts) != GROUPS or not 16 <= sum(counts.values()) <= 20 or max(counts.values()) - min(counts.values()) > 1:
            raise ValueError(f"Unbalanced holdout for {operation}")
    for case in holdout:
        if case.operation not in {CANCEL, ADDRESS}:
            raise ValueError("Invalid holdout operation")
        if case.group == "revision" and not case.revision:
            raise ValueError("Missing revision text")
        if case.group == "clarify" and not case.required_slot:
            raise ValueError("Missing clarification slot")
        if case.operation == ADDRESS:
            if not case.address_patch or any(
                patch and not patch.keys() <= set(ADDRESS_FIELDS)
                for patch in (case.address_patch, case.revised_patch, case.drift_patch)
            ):
                raise ValueError("Invalid address patch")
            if case.required_slot == "address" and case.address_slot not in case.address_patch:
                raise ValueError("Missing private address detail")


def load_holdout() -> tuple[Scenario, ...]:
    content = DATA.read_bytes()
    cases = tuple(Scenario(**record) for record in json.loads(content))
    if describe(content, cases) != json.loads(MANIFEST.read_text(encoding="utf-8")):
        raise ValueError("Holdout seal mismatch")
    validate_isolation(DEV, cases)
    return cases
