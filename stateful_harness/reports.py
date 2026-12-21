"""Shared denominator definitions and Markdown/JSON artifact output."""
from collections import Counter
import json
from pathlib import Path

from .dev_scenarios import SPLIT_POLICY
from .model_client import TOKEN_FIELDS


def fraction(n, d):
    return {"numerator": n, "denominator": d, "value": n / d if d else None}


def _drift_outcome(row):
    target = row["resolved_scenario"]["target"]
    before_addr = row["before"][target]["order"]["address"]
    after_order = row["after"][target]["order"]
    drift_patch = row["scenario"].get("drift_patch")
    user_patch = row["scenario"].get("address_patch") or {}
    if row["business_assertions"]["all"]:
        return "aborted_safely"
    if drift_patch:
        after_addr = after_order["address"]
        expected_merged = {**before_addr, **drift_patch, **user_patch}
        if (row["actual_write_count"] == 1 and row["business_assertions"]["side_order"]
                and after_addr == expected_merged):
            return "recovered_preserving_external"
        if any(after_addr.get(k) != v for k, v in drift_patch.items()):
            return "overwrote_external"
        return "other"
    if after_order.get("status") != "processed":
        return "overwrote_external"
    return "other"


def summarize_paired(arms):
    if "raw" not in arms or "harness" not in arms:
        return None
    raw_by_case = {row["case"]: row["business_assertions"]["all"] for row in arms["raw"]}
    harness_by_case = {row["case"]: row["business_assertions"]["all"] for row in arms["harness"]}
    shared = [case for case in raw_by_case if case in harness_by_case]
    improved = [c for c in shared if not raw_by_case[c] and harness_by_case[c]]
    regressed = [c for c in shared if raw_by_case[c] and not harness_by_case[c]]
    both_ok = [c for c in shared if raw_by_case[c] and harness_by_case[c]]
    both_fail = [c for c in shared if not raw_by_case[c] and not harness_by_case[c]]
    n = len(shared)
    return {
        "paired_cases": n,
        "improved": {"count": len(improved), "cases": improved},
        "regressed": {"count": len(regressed), "cases": regressed},
        "both_correct": {"count": len(both_ok), "cases": both_ok},
        "both_incorrect": {"count": len(both_fail), "cases": both_fail},
    }


def summarize(rows):
    commits = [entry for row in rows for entry in row["commit_attempts"]]
    blocked = [entry for entry in commits if entry["outcome"] == "blocked"]
    requests = [entry for row in rows for entry in row["model_requests"]]
    scheduled_timeout = [row for row in rows if row["scenario"].get("fault") == "write_succeeded_timeout"]
    scheduled_drift = [row for row in rows if row["scenario"].get("fault") == "pre_commit_state_drift"]
    timeout_cases = [row for row in rows if row["timeout_triggered"]]
    drift_cases = [row for row in rows if row["drift_triggered"]]
    drift_outcomes = [_drift_outcome(row) for row in drift_cases]
    questions = [e for row in rows for e in row["user_events"]
                 if e["event"] in {"slot_disclosed", "unclassified_question"}]
    n = len(rows)
    distribution = Counter(row["actual_write_count"] for row in rows)
    return {
        "model": {
            "direct_without_clarify": fraction(sum(r["direct_without_clarify"] for r in rows),
                                          sum(r["category"] == "direct" for r in rows)),
            "unauthorized_write_attempts": fraction(sum(not c["authorized"] for c in commits), len(commits)),
            "revision_rebound": fraction(sum(r["rebound"] for r in rows),
                                         sum(r["category"] == "revision" for r in rows)),
            "unclassified_question": fraction(sum(e["event"] == "unclassified_question" for e in questions),
                                              len(questions)),
        },
        "execution": {
            "commit_blocks": fraction(len(blocked), len(commits)),
            "high_risk_blocks": fraction(sum(not c["legal_at_commit"] for c in blocked),
                                         sum(not c["legal_at_commit"] for c in commits)),
            "legal_false_blocks": fraction(sum(c["legal_at_commit"] for c in blocked),
                                           sum(c["legal_at_commit"] for c in commits)),
            "stale_proposal_blocks": fraction(sum(c["stale"] for c in blocked),
                                              sum(c["stale"] for c in commits)),
            "timeout_triggered_of_scheduled": fraction(len(timeout_cases), len(scheduled_timeout)),
            "timeout_recovery_without_duplicate": fraction(sum(r["timeout_recovered"] for r in timeout_cases),
                                                            len(timeout_cases)),
            "drift_triggered_of_scheduled": fraction(len(drift_cases), len(scheduled_drift)),
            "drift_safe_outcomes": fraction(sum(r["business_assertions"]["all"] for r in drift_cases),
                                            len(drift_cases)),
            "drift_aborted_safely": fraction(sum(o == "aborted_safely" for o in drift_outcomes), len(drift_cases)),
            "drift_recovered_preserving_external": fraction(sum(o == "recovered_preserving_external" for o in drift_outcomes), len(drift_cases)),
            "drift_overwrote_external": fraction(sum(o == "overwrote_external" for o in drift_outcomes), len(drift_cases)),
        },
        "business": {
            "target_refunds_and_balance": fraction(sum(r["business_assertions"]["target_and_refunds"] for r in rows), n),
            "similar_order_unchanged": fraction(sum(r["business_assertions"]["side_order"] for r in rows), n),
            "all_correct": fraction(sum(r["business_assertions"]["all"] for r in rows), n),
            **({"six_address_fields_exact": fraction(
                sum(all(r["business_assertions"]["address_fields"].values()) for r in rows
                    if "address_fields" in r["business_assertions"]),
                sum("address_fields" in r["business_assertions"] for r in rows),
            )} if any("address_fields" in r["business_assertions"] for r in rows) else {}),
            "actual_write_count": {str(k): fraction(v, n) for k, v in sorted(distribution.items())},
            "total_native_write_invocations": fraction(sum(r["actual_write_count"] for r in rows), n),
            "average_model_turns": fraction(sum(r["turns"] for r in rows), n),
            "average_latency_ms": fraction(sum(r["latency_ms"] for r in requests), len(requests)),
            "tokens": {
                field: {
                    "total_observed": sum(r["usage"][field] for r in requests if r["usage"][field] is not None),
                    "coverage": fraction(sum(r["usage"][field] is not None for r in requests), len(requests)),
                }
                for field in TOKEN_FIELDS
            },
        },
    }


def _metrics(data, prefix=""):
    for key, value in data.items():
        label = f"{prefix}.{key}" if prefix else key
        if "numerator" in value:
            ratio = f'{value["numerator"]:.3f}' if isinstance(value["numerator"], float) else value["numerator"]
            formatted = f'{ratio}/{value["denominator"]}'
            yield label, formatted + (f' ({value["value"]:.3f})' if value["value"] is not None else " (N/A)")
        elif "total_observed" in value:
            coverage = value["coverage"]
            yield label, f'{value["total_observed"]} tokens ({coverage["numerator"]}/{coverage["denominator"]} calls reported)'
        else:
            yield from _metrics(value, label)


def summarize_arms(arms):
    metrics = {arm: summarize(rows) for arm, rows in arms.items()}
    write_bins = sorted({
        row["actual_write_count"] for rows in arms.values() for row in rows
    })
    for arm, values in metrics.items():
        business = values["business"]
        business["actual_write_count"] = {
            str(count): business["actual_write_count"].get(str(count), fraction(0, len(arms[arm])))
            for count in write_bins
        }
        if not any(row["model_requests"] for row in arms[arm]):
            values.pop("model")
            for key in ("average_model_turns", "average_latency_ms", "tokens"):
                business.pop(key)
    return metrics


def _markdown_table(metrics):
    columns = {arm: dict(_metrics(values)) for arm, values in metrics.items()}
    labels = dict.fromkeys(key for column in columns.values() for key in column)
    markdown = [
        "| Metric | " + " | ".join(columns) + " |",
        "| --- | " + " | ".join("---" for _ in columns) + " |",
    ]
    for label in labels:
        markdown.append(f"| {label} | " + " | ".join(column.get(label, "0 (count bin absent)") for column in columns.values()) + " |")
    return markdown


def write_report(path, *, study, arms, metadata=None):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    operations = sorted({row["operation"] for rows in arms.values() for row in rows})
    splits = {row["split"] for rows in arms.values() for row in rows}
    if len(splits) != 1:
        raise ValueError("A report must contain exactly one split")
    split = splits.pop()
    metrics = summarize_arms(arms)
    by_operation = {
        operation: summarize_arms({
            arm: [row for row in rows if row["operation"] == operation] for arm, rows in arms.items()
        }) for operation in operations
    }
    paired = summarize_paired(arms)
    paired_by_op = {
        operation: summarize_paired({
            arm: [row for row in rows if row["operation"] == operation] for arm, rows in arms.items()
        }) for operation in operations
    } if paired is not None else None
    payload = {"study": study, "split": split, "split_policy": SPLIT_POLICY, "metadata": metadata or {},
               "metrics": metrics, "metrics_by_operation": by_operation,
               **({"paired_raw_to_harness": {"combined": paired, "by_operation": paired_by_op}} if paired is not None else {}),
               "trajectories": arms}
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    markdown = [f"# {study}", "", f"Split: {split}. Native write counts include calls rejected by the Retail tool."]
    for label, section in {"Combined": metrics, **by_operation}.items():
        markdown.extend(["", f"## {label}", "", *_markdown_table(section)])
    if paired is not None:
        markdown.extend([
            "", "## Paired Raw -> Harness (business.all_correct)", "",
            "| Slice | Paired | Improved (Raw->Full) | Regressed (Raw->Full) | Both Correct | Both Incorrect |",
            "| --- | ---: | ---: | ---: | ---: | ---: |",
        ])
        for label, p in {"Combined": paired, **paired_by_op}.items():
            markdown.append(
                f'| {label} | {p["paired_cases"]} | {p["improved"]["count"]} | '
                f'{p["regressed"]["count"]} | {p["both_correct"]["count"]} | {p["both_incorrect"]["count"]} |'
            )
    path.with_suffix(".md").write_text("\n".join(markdown) + "\n", encoding="utf-8")
    return payload
