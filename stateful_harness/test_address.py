from dataclasses import replace
import unittest
from unittest.mock import patch

from .closed_loop import ADDRESS_TOOLS, order_catalog, run_episode
from .dev_scenarios import DEV, Scenario
from .eval_replay import replay
from .harness import StatefulHarness
from .holdout import load_holdout, validate_isolation
from .mock_model import MockModel
from .operations import ADDRESS, ADDRESS_FIELDS, CANCEL
from .retail import FaultWrapper
from .protocol import Episode, ScriptedUser

ADDRESS_DEV = tuple(case for case in DEV if case.operation == ADDRESS)


class AddressTests(unittest.TestCase):
    def test_patch_reread_preserves_external_field_and_commit_retries_once(self):
        case = replace(ADDRESS_DEV[19], fault=None,
                       drift_patch=None, address_patch={"address1": "102 Grove Road"})
        episode = Episode(case, "harness", address_patch=True)
        value = case.address_patch
        self.assertEqual(episode.propose(case.target, value, 1)[0]["address_changes"],
                         {"address1": {"from": "18 Alder Lane", "to": "102 Grove Road"}})
        original = episode.engine.active
        order = episode.retail.tools.get_order_details(case.target)
        order.address.zip = "97228"
        self.assertEqual(episode.commit(case.target, value, 2)["feedback"], "state_changed_repropose")
        self.assertEqual(episode.propose(case.target, value, 3)[0]["feedback"], "reread_order_before_repropose")
        self.assertEqual(episode.retail.actual_write_count, 0)
        order_catalog(episode)
        episode.propose(case.target, value, 4)
        self.assertIsNot(episode.engine.confirmed, original)
        episode.fault.timeout_pending = True
        self.assertEqual(episode.commit(case.target, value, 5)["outcome"], "recovered_completed")
        self.assertEqual(episode.commit(case.target, value, 6)["outcome"], "recovered_completed")
        self.assertEqual(episode.retail.actual_write_count, 1)
        final = episode.retail.snapshot(case.target).order["address"]
        self.assertEqual(final, {**episode.before[case.target].order["address"], "zip": "97228", **value})

    def test_patch_same_field_drift_requires_new_confirmation(self):
        case = ADDRESS_DEV[0]
        retail = case.build()
        engine = StatefulHarness(FaultWrapper(retail), address_patch=True)
        value = {"address1": "102 Grove Road"}
        first = engine.propose_write(ADDRESS, case.account_id, case.target, value)
        engine.confirm(first)
        retail.tools.get_order_details(case.target).address.address1 = "900 Birch Road"
        self.assertEqual(engine.commit(first), "blocked")
        engine.acknowledge_order_reads([case.target])
        second = engine.propose_write(ADDRESS, case.account_id, case.target, value)
        self.assertEqual(second.address_changes["address1"]["from"], "900 Birch Road")
        self.assertEqual(engine.commit(first), "blocked")
        self.assertEqual(engine.commit(second), "blocked")
        self.assertEqual(retail.actual_write_count, 0)
        engine.confirm(second)
        self.assertEqual(engine.commit(second), "completed")
        self.assertEqual(retail.actual_write_count, 1)

    def test_patch_tool_path_and_explicit_clear(self):
        case = replace(ADDRESS_DEV[0], revision="Actually, clear the unit on yesterday's order.",
                       revised_patch={"address2": ""})
        row = run_episode(case, "harness", MockModel(case, address_patch=True), 8, address_patch=True)
        self.assertTrue(row["business_assertions"]["all"])
        self.assertEqual(row["actual_write_count"], 1)
        self.assertEqual(row["after"][case.target]["order"]["address"]["address2"], "")

    def test_compat_requires_read_and_only_confirms_diff(self):
        case = ADDRESS_DEV[0]
        episode = Episode(case, "harness", address_compat_patch=True)
        full = case.requested()
        self.assertEqual(episode.propose(case.target, full, 1)[0]["feedback"], "read_order_before_propose")
        order_catalog(episode)
        result, _ = episode.propose(case.target, full, 2)
        self.assertEqual(set(result["address_changes"]), set(case.address_patch))
        self.assertEqual(episode.commit(case.target, full, 3)["outcome"], "completed")

    def test_compat_recovery_keeps_anchor_and_ignores_stale_echo(self):
        case = ADDRESS_DEV[0]
        retail = case.build()
        engine = StatefulHarness(FaultWrapper(retail), address_compat_patch=True)
        order = case.target
        old = retail.snapshot(order)
        full = {**old.order["address"], "address1": "99 Pine", "zip": "97228"}
        engine.record_order_reads({order: old})
        first = engine.propose_write(ADDRESS, case.account_id, order, full)
        engine.confirm(first)
        changed = retail.tools.get_order_details(order).address
        changed.address2, changed.zip = "Receiving Desk", "97228"
        self.assertEqual(engine.commit(first), "blocked")
        engine.record_order_reads({order: retail.snapshot(order)})
        self.assertIsNone(engine.propose_write(ADDRESS, case.account_id, order, {**full, "address2": "Other"}))
        self.assertEqual(engine.audit.harness_events[-1]["feedback"], "unexpected_scope_expansion")
        second = engine.propose_write(ADDRESS, case.account_id, order, full)
        self.assertEqual(second.value, {"address1": "99 Pine"})
        self.assertIn("stale_field_ignored", [e["event"] for e in engine.audit.harness_events])
        self.assertEqual(engine.commit(second), "blocked")
        engine.confirm(second)
        self.assertEqual(engine.commit(second), "completed")
        self.assertEqual(retail.snapshot(order).order["address"], {**full, "address2": "Receiving Desk"})

    def test_compat_same_field_drift_cannot_change_confirmed_target(self):
        case = ADDRESS_DEV[0]
        retail = case.build()
        engine = StatefulHarness(FaultWrapper(retail), address_compat_patch=True)
        order = case.target
        old = retail.snapshot(order)
        full = case.requested()
        engine.record_order_reads({order: old})
        first = engine.propose_write(ADDRESS, case.account_id, order, full)
        engine.confirm(first)
        retail.tools.get_order_details(order).address.address1 = "900 Birch Road"
        self.assertEqual(engine.commit(first), "blocked")
        engine.record_order_reads({order: retail.snapshot(order)})
        self.assertIsNone(engine.propose_write(ADDRESS, case.account_id, order, old.order["address"]))
        self.assertEqual(engine.audit.harness_events[-1]["feedback"], "confirmed_patch_changed")
        second = engine.propose_write(ADDRESS, case.account_id, order, full)
        self.assertEqual(second.address_changes["address1"]["from"], "900 Birch Road")
        engine.revise("Use another address")
        self.assertFalse(engine.recovery_anchor)
        self.assertEqual(engine.commit(second), "blocked")

    def test_compat_timeout_replays_same_confirmed_patch(self):
        case = ADDRESS_DEV[16]
        episode = Episode(case, "harness", address_compat_patch=True)
        order_catalog(episode)
        full = case.requested()
        episode.propose(case.target, full, 2)
        self.assertEqual(episode.commit(case.target, full, 3)["outcome"], "recovered_completed")
        self.assertEqual(episode.commit(case.target, full, 4)["outcome"], "recovered_completed")
        self.assertEqual(episode.retail.actual_write_count, 1)

    def test_native_partial_update_preserves_remaining_fields(self):
        case = ADDRESS_DEV[0]
        retail = case.build()
        harness = StatefulHarness(FaultWrapper(retail))
        before = retail.snapshot(case.target)
        address = dict(case.requested(), address1=" 81 Alder Lane ")
        proposal = harness.propose_write(ADDRESS, case.account_id, case.target, address)
        self.assertEqual(proposal.value["address1"], "81 Alder Lane")
        address["city"] = "Wrong city"
        self.assertEqual(harness.confirm(proposal), "confirmed")
        with patch.object(retail.tools, "modify_pending_order_address",
                          wraps=retail.tools.modify_pending_order_address) as native:
            self.assertEqual(harness.commit(proposal), "completed")
        native.assert_called_once_with(case.target, **case.requested())
        after = retail.snapshot(case.target)
        self.assertEqual(after.order, dict(before.order, address=case.requested()))
        self.assertEqual(before.order["address"]["address1"], "18 Alder Lane")

    def test_rejects_incomplete_address_and_unconfirmed_full_address(self):
        case = ADDRESS_DEV[0]
        retail = case.build()
        harness = StatefulHarness(FaultWrapper(retail))
        missing = case.requested()
        del missing["city"]
        self.assertIsNone(harness.propose_write(ADDRESS, case.account_id, case.target, missing))
        proposal = harness.propose_write(ADDRESS, case.account_id, case.target, case.requested())
        self.assertEqual(harness.commit(proposal), "blocked")
        self.assertEqual(retail.actual_write_count, 0)

    def test_address_only_drift_changes_hash_and_blocks(self):
        case = ADDRESS_DEV[19]
        retail = case.build()
        harness = StatefulHarness(FaultWrapper(retail))
        proposal = harness.propose_write(ADDRESS, case.account_id, case.target, case.requested())
        harness.confirm(proposal)
        order = retail.tools.get_order_details(case.target)
        before_status = order.status
        order.address.address2 = "Changed elsewhere"
        self.assertEqual(order.status, before_status)
        self.assertNotEqual(retail.snapshot(case.target).state_hash(), proposal.state_hash)
        self.assertEqual(harness.commit(proposal), "blocked")
        self.assertEqual(retail.actual_write_count, 0)

    def test_dev40_requires_catalog_reread_before_reproposal(self):
        case = next(case for case in ADDRESS_DEV if case.id == "dev-40")
        episode = Episode(case, "harness")
        engine = episode.engine
        stale = case.requested()
        episode.propose(case.target, stale, 1)
        self.assertEqual(episode.commit(case.target, stale, 2)["feedback"], "state_changed_repropose")
        self.assertEqual(episode.propose(case.target, stale, 3)[0]["feedback"],
                         "reread_order_before_repropose")
        self.assertEqual(episode.retail.actual_write_count, 0)

        current = next(row["address"] for row in order_catalog(episode) if row["order_id"] == case.target)
        self.assertEqual(current["address2"], "Receiving Desk")
        rebased = dict(current, zip=stale["zip"])
        proposal = engine.propose_write(ADDRESS, case.account_id, case.target, rebased)
        self.assertIsNotNone(proposal)
        self.assertEqual(engine.confirm(proposal), "confirmed")
        self.assertEqual(engine.commit(proposal), "completed")
        self.assertEqual(episode.retail.snapshot(case.target).order["address"], rebased)
        self.assertEqual(episode.retail.actual_write_count, 1)

    def test_same_address_retry_counts_as_second_native_write(self):
        case = ADDRESS_DEV[16]
        raw, full = (replay(case, executor) for executor in ("raw", "harness"))
        self.assertEqual(raw["after"], full["after"])
        self.assertEqual(raw["actual_write_count"], 2)
        self.assertFalse(raw["business_assertions"]["all"])
        self.assertEqual(full["actual_write_count"], 1)
        self.assertTrue(full["timeout_recovered"])

    def test_revised_same_order_rejects_stale_parameters(self):
        result = replay(ADDRESS_DEV[8], "harness")
        self.assertEqual(result["commit_attempts"][0]["outcome"], "blocked")
        self.assertTrue(result["commit_attempts"][0]["stale"])
        self.assertEqual(result["actual_write_count"], 1)
        self.assertTrue(all(result["business_assertions"]["address_fields"].values()))

    def test_address_user_only_releases_requested_private_field(self):
        case = ADDRESS_DEV[5]
        user = ScriptedUser(case)
        self.assertEqual(user.on_proposal(case.target, case.requested())[0], "decline")
        self.assertEqual(user.ask("What is the new street line?"), "97 Oak Road.")
        self.assertEqual(user.on_proposal(case.target, case.requested())[0], "confirm")
        self.assertNotIn(case.target, user.ask("Which street and amount?"))

    def test_mock_and_replay_for_all_address_dev_cases(self):
        self.assertEqual(len(ADDRESS_DEV), 20)
        self.assertTrue({"confirm", "revise"}.isdisjoint(t["function"]["name"] for t in ADDRESS_TOOLS))
        for case in ADDRESS_DEV:
            with self.subTest(case=case.id):
                fixed = replay(case, "harness")
                closed = run_episode(case, "harness", MockModel(case), 8)
                self.assertTrue(fixed["business_assertions"]["all"])
                self.assertTrue(closed["business_assertions"]["all"])
                self.assertEqual(set(closed["business_assertions"]["address_fields"]), set(ADDRESS_FIELDS))


from .holdout import DATA as HOLDOUT_DATA


@unittest.skipUnless(HOLDOUT_DATA.exists(), "Sealed holdout_scenarios.json is excluded from public release")
class HoldoutTests(unittest.TestCase):
    def test_seal_and_isolation_without_building_any_episode(self):
        with patch.object(Scenario, "build", side_effect=AssertionError("Holdout execution forbidden in tests")):
            cases = load_holdout()
        self.assertEqual(len(cases), 40)
        self.assertEqual({case.operation for case in cases}, {CANCEL, ADDRESS})
        self.assertFalse({c.account_id for c in DEV} & {c.account_id for c in cases})
        self.assertFalse({order for c in DEV for order in c.orders} & {order for c in cases for order in c.orders})
        self.assertFalse({c.template_family for c in DEV} & {c.template_family for c in cases})

    def test_template_family_overlap_is_rejected(self):
        cases = load_holdout()
        contaminated = (replace(cases[0], template_family=DEV[4].template_family), *cases[1:])
        with self.assertRaisesRegex(ValueError, "template family"):
            validate_isolation(DEV, contaminated)

    def test_changed_hash_is_rejected(self):
        with patch("stateful_harness.holdout.hashlib.sha256") as sha:
            sha.return_value.hexdigest.return_value = "0" * 64
            with self.assertRaisesRegex(ValueError, "seal mismatch"):
                load_holdout()
