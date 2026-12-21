import unittest
from unittest.mock import patch

from .harness import Proposal
from .retail import RetailTools, VENDOR
from .smoke import CARD, CASES, FIRST, REASON, SECOND, USER, fixture, run_case


class HarnessTests(unittest.TestCase):
    def test_uses_vendored_tools_and_detached_snapshots(self):
        import inspect

        self.assertTrue(inspect.getfile(RetailTools).startswith(str(VENDOR)))
        harness = fixture()
        retail = harness.fault.retail
        before = retail.snapshot(FIRST)
        retail.tools.get_order_details(FIRST).status = "processed"
        self.assertEqual(before.order["status"], "pending")
        self.assertNotEqual(before.state_hash(), retail.snapshot(FIRST).state_hash())

    def test_balance_drift_blocks_commit(self):
        harness = fixture()
        proposal = harness.propose(USER, FIRST, REASON)
        harness.confirm(proposal)
        retail = harness.fault.retail
        retail.tools.get_user_details(USER).payment_methods[CARD].balance += 1
        self.assertEqual(harness.commit(proposal), "blocked")
        self.assertEqual(retail.actual_write_count, 0)

    def test_unverified_timeout_is_unknown_and_not_retried(self):
        harness = fixture(write_succeeded_timeout=True)
        proposal = harness.propose(USER, FIRST, REASON)
        harness.confirm(proposal)
        retail = harness.fault.retail
        before = retail.snapshot(FIRST)
        with patch.object(retail, "snapshot", side_effect=[before, before]):
            self.assertEqual(harness.commit(proposal), "unknown")
        self.assertEqual(harness.commit(proposal), "unknown")
        self.assertEqual(retail.actual_write_count, 1)

    def test_new_proposal_alone_invalidates_confirmation(self):
        harness = fixture()
        old = harness.propose(USER, FIRST, REASON)
        harness.confirm(old)
        new = harness.propose(USER, SECOND, REASON)
        self.assertIsInstance(new, Proposal)
        self.assertEqual(new.proposal_version, old.proposal_version + 1)
        self.assertEqual(harness.commit(old), "blocked")
        self.assertEqual(harness.commit(new), "blocked")
        self.assertEqual(harness.fault.retail.actual_write_count, 0)

    def test_policy_and_ownership(self):
        harness = fixture()
        retail = harness.fault.retail
        self.assertIsNone(harness.propose("different_user", FIRST, REASON))
        self.assertIsNone(harness.propose(USER, FIRST, "unsupported"))
        retail.tools.get_order_details(FIRST).status = "processed"
        self.assertIsNone(harness.propose(USER, FIRST, REASON))
        self.assertEqual(retail.actual_write_count, 0)

    def test_smoke_paths(self):
        for name in CASES:
            with self.subTest(name=name):
                result = run_case(name)
                self.assertTrue(result["passed"], result["business_assertions"])


if __name__ == "__main__":
    unittest.main()
