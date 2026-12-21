"""Run offline tests and generate both Day 3–5 evaluation tables."""
from unittest import TestSuite, defaultTestLoader, TextTestRunner
from unittest.mock import patch


def main() -> None:
    # The offline entry point creates no LLM clients. LiteLLM otherwise registers
    # a shutdown callback that opens a loopback socket even for Retail-only runs.
    cleanup = "litellm.llms.custom_httpx.async_client_cleanup.register_async_client_cleanup"
    with patch(cleanup):
        from .closed_loop import run_episode
        from .dev_scenarios import DEV
        from .eval_replay import replay
        from .mock_model import MockModel
        from .reports import write_report
        from . import test_address, test_dev, test_harness, test_training

    suite = TestSuite(defaultTestLoader.loadTestsFromModule(module)
                      for module in (test_harness, test_dev, test_address, test_training))
    if not TextTestRunner(verbosity=1).run(suite).wasSuccessful():
        raise SystemExit(1)
    executors = ("raw", "harness")
    write_report(
        "stateful_harness/results/table1_replay.json", study="Table 1. Fixed trajectory replay",
        arms={executor: [replay(case, executor) for case in DEV] for executor in executors},
    )
    write_report(
        "stateful_harness/results/table2_mock.json", study="Table 2. Closed loop (Mock)",
        arms={executor: [run_episode(case, executor, MockModel(case), 8) for case in DEV]
              for executor in executors},
        metadata={"model": "scripted_mock", "max_turns": 8},
    )


if __name__ == "__main__":
    main()
