"""Pure precondition tests: no MCP/editor connections or database writes."""
import copy
import unittest

from live_connection_followup import DOCUMENT, REVIEWED_SNAPSHOT, require_start


class FollowupGateTests(unittest.TestCase):
    def setUp(self):
        self.view = dict(complete=True, snapshot_id=REVIEWED_SNAPSHOT, schematic_uuid=DOCUMENT,
                         components=[dict(uuid=r, reference=r) for r in ("R1", "R2", "R3", "R4")],
                         nets=[dict(pins=[dict(symbol_uuid=r, number="1") for r in ("R1", "R2", "R3", "R4")])]
                         + [dict(pins=[dict(symbol_uuid=r, number="2")]) for r in ("R1", "R2", "R3", "R4")])
        self.receipt = dict(blocked=False, result=dict(status="needs_reconciliation"),
                            reconciliation=dict(user_reviewed_current_state=True,
                                                reviewed_snapshot_id=REVIEWED_SNAPSHOT))

    def test_exact_reviewed_start_allowed(self):
        require_start(self.view, 7, self.receipt)

    def test_every_prior_followup_receipt_refuses(self):
        for count in (0, 6, 8, 9, 10):
            with self.subTest(count=count), self.assertRaises(RuntimeError):
                require_start(self.view, count, self.receipt)

    def test_changed_incomplete_or_wrong_live_state_refuses(self):
        for field, value in (("snapshot_id", "changed"), ("complete", False),
                             ("schematic_uuid", "other"), ("nets", [])):
            view = dict(self.view, **{field: value})
            with self.subTest(field=field), self.assertRaises(RuntimeError):
                require_start(view, 7, self.receipt)

    def test_missing_or_unreviewed_recovery_refuses(self):
        variants = [dict(self.receipt, blocked=True), dict(self.receipt, reconciliation=None),
                    dict(self.receipt, result=dict(status="applied_verified"))]
        for field, value in (("user_reviewed_current_state", False), ("reviewed_snapshot_id", "other")):
            receipt = copy.deepcopy(self.receipt)
            receipt["reconciliation"][field] = value
            variants.append(receipt)
        for receipt in variants:
            with self.subTest(receipt=receipt), self.assertRaises(RuntimeError):
                require_start(self.view, 7, receipt)


if __name__ == "__main__":
    unittest.main()
