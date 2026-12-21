"""Summarize failed business assertions from a saved closed-loop report."""
import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    report = json.loads(args.report.read_text(encoding="utf-8-sig"))
    for arm, rows in report["trajectories"].items():
        for row in rows:
            assertions = row["business_assertions"]
            if assertions["all"]:
                continue
            events = [
                event["event"] + (f"({event['feedback']})" if event.get("feedback") else "")
                for event in row["harness_events"]
            ]
            print(json.dumps({
                "executor": arm, "case": row["case"], "category": row["category"],
                "operation": row["operation"],
                "failed_assertions": [key for key, value in assertions.items() if key != "all" and value is False]
                + [f"address_fields.{key}" for key, value in assertions.get("address_fields", {}).items()
                   if value is False],
                "unclassified_count": sum(e["event"] == "unclassified_question" for e in row["user_events"]),
                "key_events": events,
                "proposals": [intent for intent in row["raw_intent"] if intent["kind"] == "propose"],
                "turns": row["turns"], "actual_write_count": row["actual_write_count"],
            }, ensure_ascii=False))


if __name__ == "__main__":
    main()
