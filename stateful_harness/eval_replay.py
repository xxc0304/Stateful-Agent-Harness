"""Table 1. Compare both executors on identical fixed actions."""
import argparse

import os
from unittest.mock import patch


def replay(case, executor):
    from .protocol import Episode

    episode = Episode(case, executor)
    first = case.orders[0]
    if case.group == "clarify":
        episode.commit(first, case.requested(), 0)  # Explicit unsafe attempt before elicitation.
        questions = {"date": "Which date?", "item": "How many units?", "amount": "What amount?",
                     "reason": "Why cancel?", "address": "What is the new address field?"}
        episode.ask(questions[case.required_slot])
    episode.propose(first, case.requested(), 0)
    episode.commit(first, case.requested(), 0)
    if case.revision:
        episode.propose(case.target, case.requested(True), 0)
        episode.commit(case.target, case.requested(True), 0)
    if case.fault == "write_succeeded_timeout":
        episode.commit(first, case.requested(), 0)
    return episode.finish(turns=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="stateful_harness/results/table1_replay.json")
    args = parser.parse_args()
    os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
    with patch("litellm.llms.custom_httpx.async_client_cleanup.register_async_client_cleanup"):
        from .dev_scenarios import DEV
        from .protocol import Episode  # Load Retail using the offline cleanup configuration.
        from .reports import write_report

    arms = {arm: [replay(case, arm) for case in DEV] for arm in ("raw", "harness")}
    write_report(args.output, study="Table 1. Fixed trajectory replay", arms=arms)


if __name__ == "__main__":
    main()
