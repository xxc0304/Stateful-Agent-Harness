#!/usr/bin/env python3
"""Pure-CPU offline demonstration comparing Raw vs. Full Stateful Harness.

Runs three representative scenarios from the public dev suite (no LLM/API/GPU required):
1. Normal order cancellation (direct): confirms zero false blocking.
2. Pre-commit state drift (Lost Update): Raw overwrites / fails vs. Full detects
   state-hash mismatch and enforces Read-After-Drift before re-proposal.
3. Write-succeeded response timeout: Raw double-invokes native write tool vs.
   Full reconciles via independent read-back with actual_write_count == 1.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from stateful_harness.dev_scenarios import DEV
from stateful_harness.eval_replay import replay


def main() -> None:
    # Pick 3 illustrative cases from DEV:
    # - a direct case
    # - a pre_commit_state_drift fault case
    # - a write_succeeded_timeout fault case
    direct_case = next(c for c in DEV if c.group == "direct")
    drift_case = next(c for c in DEV if c.group == "fault" and c.fault == "pre_commit_state_drift")
    timeout_case = next(c for c in DEV if c.group == "fault" and c.fault == "write_succeeded_timeout")

    for label, case in [
        ("1. Direct Cancellation (Zero False Block)", direct_case),
        ("2. Pre-Commit State Drift (OCC + Read-After-Drift)", drift_case),
        ("3. Write-Succeeded Timeout (Read-Back Reconciliation)", timeout_case),
    ]:
        print(f"=== {label} [{case.id}] ===")
        for arm in ("raw", "harness"):
            res = replay(case, arm)
            summary = {
                "arm": arm,
                "all_correct": res["business_assertions"]["all"],
                "actual_write_count": res["actual_write_count"],
                "timeout_triggered": res.get("timeout_triggered", False),
                "timeout_recovered": res.get("timeout_recovered", False),
                "drift_triggered": res.get("drift_triggered", False),
                "drift_aborted_safely": res.get("drift_aborted_safely", False),
                "business_assertions": res["business_assertions"],
            }
            print(" ", json.dumps(summary))
        print()


if __name__ == "__main__":
    main()
