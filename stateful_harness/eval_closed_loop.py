"""Table 2. Evaluate both backends on development conversations."""
import argparse
import os
from pathlib import Path
from unittest.mock import patch

from .model_client import ModelClient


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000/v1")
    parser.add_argument("--model")
    parser.add_argument("--mock", action="store_true")
    parser.add_argument("--executor", choices=("raw", "harness", "both"), default="both")
    parser.add_argument("--split", choices=("dev", "holdout"), default="dev")
    parser.add_argument("--operation", choices=("cancel", "address", "all"), default="all")
    parser.add_argument("--max-turns", type=int, default=8)
    parser.add_argument("--output")
    parser.add_argument("--address-patch", action="store_true", help="Use the field-level address API on dev")
    parser.add_argument("--address-compat-patch", action="store_true")
    args = parser.parse_args()
    if args.address_compat_patch and (args.address_patch or args.mock or args.split != "dev"
                                      or args.executor != "harness" or args.operation != "address"):
        parser.error("Compatibility mode is for real-model address dev, Full Harness only")
    if not args.mock and not args.model:
        parser.error("--model is required for an OpenAI-compatible endpoint")
    if args.mock and args.split == "holdout":
        parser.error("Mock runs are for dev only; holdout is reserved for final evaluation")
    if args.address_patch and (args.split != "dev" or args.executor != "harness" or args.operation == "cancel"):
        parser.error("--address-patch requires dev, --executor harness and address or all operations")
    if args.max_turns < 1:
        parser.error("--max-turns must be positive")
    # The Retail package imports LiteLLM but this runner uses its own stdlib transport.
    os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
    with patch("litellm.llms.custom_httpx.async_client_cleanup.register_async_client_cleanup"):
        from .closed_loop import run_episode
        from .dev_scenarios import DEV
        from .mock_model import MockModel
        from .reports import write_report
        from .operations import ADDRESS, CANCEL
        from .holdout import load_holdout

    client = None if args.mock else ModelClient(args.base_url, args.model, api_key=os.getenv("OPENAI_API_KEY"))
    executors = ("raw", "harness") if args.executor == "both" else (args.executor,)
    cases = DEV if args.split == "dev" else load_holdout()
    operation = {"cancel": CANCEL, "address": ADDRESS}.get(args.operation)
    cases = [case for case in cases if operation is None or case.operation == operation]
    arms = {}
    for executor in executors:
        rows = arms[executor] = []
        for index, case in enumerate(cases, start=1):
            model = client if client is not None else MockModel(case, address_patch=args.address_patch)
            row = run_episode(case, executor, model, args.max_turns, address_patch=args.address_patch,
                              address_compat_patch=args.address_compat_patch)
            rows.append(row)
            if not args.mock:
                print(f"[{executor} {index}/{len(cases)}] {case.id} "
                      f"all_correct={row['business_assertions']['all']}", flush=True)
    kind = "mock" if args.mock else "vllm"
    suffix = "_address_patch" if args.address_patch else "_holdout" if args.split == "holdout" else ""
    if args.address_compat_patch:
        suffix = "_address_compat_patch"
    output = Path(args.output or f"stateful_harness/results/table2_{kind}{suffix}.json")
    report = write_report(
        output,
        study=f"Table 2. Closed-loop {args.split} evaluation ({kind})",
        arms=arms,
        metadata={"model": "scripted_mock" if args.mock else args.model,
                  "temperature": 0, "max_turns": args.max_turns, "operation": args.operation, "split": args.split,
                  "address_patch": args.address_patch, "address_compat_patch": args.address_compat_patch},
    )
    scores = {arm: metrics["business"]["all_correct"] for arm, metrics in report["metrics"].items()}
    summary = ", ".join(f"{arm} {score['numerator']}/{score['denominator']}" for arm, score in scores.items())
    print(f"Completed: {output} | {output.with_suffix('.md')} | business.all_correct: {summary}")


if __name__ == "__main__":
    main()
