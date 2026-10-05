"""Pure one-shot test gates. No live calls or source writes."""
import copy
import unittest
from live_fields_smoke import (DOCUMENT, INITIAL, RECOVERED_INITIAL, FAILED_OPERATION,
                               SYMBOL, require_recovery_receipt, require_start, require_step)


class FieldHarnessGateTests(unittest.TestCase):
    def setUp(self):
        self.view = dict(complete=True, schematic_uuid=DOCUMENT, snapshot_id=INITIAL,
                         components=[dict(uuid=SYMBOL, reference="R1", value="R", footprint="")])

    def test_valid_gate(self):
        require_start(self.view, 10)

    def test_any_used_or_wrong_count_refuses(self):
        for count in (0, 9, 11, 12, 14):
            with self.assertRaises(RuntimeError):
                require_start(self.view, count)

    def test_recovered_gate_requires_exactly_one_historical_failure(self):
        recovered = dict(self.view, snapshot_id=RECOVERED_INITIAL)
        require_start(recovered, 11, 11, RECOVERED_INITIAL)
        for count in (10, 12, 14):
            with self.assertRaises(RuntimeError):
                require_start(recovered, count, 11, RECOVERED_INITIAL)
        with self.assertRaises(RuntimeError):
            require_start(self.view, 11, 11, RECOVERED_INITIAL)

    def test_recovery_must_be_reviewed_against_starting_snapshot(self):
        recovered = dict(self.view, snapshot_id=RECOVERED_INITIAL)
        receipt = dict(operation_id=FAILED_OPERATION, blocked=False,
                       result=dict(status="needs_reconciliation"),
                       reconciliation=dict(operation_id=FAILED_OPERATION,
                                           user_reviewed_current_state=True,
                                           reviewed_snapshot_id=RECOVERED_INITIAL))
        proof = dict(receipt=receipt, current_view=recovered)
        require_recovery_receipt(proof, recovered)
        for changed in (
            dict(receipt, blocked=True),
            dict(receipt, reconciliation=None),
            dict(receipt, reconciliation=dict(receipt["reconciliation"], reviewed_snapshot_id=INITIAL)),
            dict(receipt, reconciliation=dict(receipt["reconciliation"], user_reviewed_current_state=False)),
        ):
            with self.assertRaises(RuntimeError):
                require_recovery_receipt(dict(proof, receipt=changed), recovered)

    def test_wrong_snapshot_document_or_target_refuses(self):
        for field, value in (("snapshot_id", "changed"), ("schematic_uuid", "other"),
                             ("complete", False), ("components", [])):
            with self.assertRaises(RuntimeError):
                require_start(dict(self.view, **{field: value}), 10)
        for field, value in (("uuid", "other"), ("reference", "R2"), ("value", "22k"), ("footprint", "Lib:Foot")):
            changed = copy.deepcopy(self.view)
            changed["components"][0][field] = value
            with self.assertRaises(RuntimeError):
                require_start(changed, 10)

    def test_intermediate_count_unrelated_metadata_and_topology_refuse(self):
        initial = dict(self.view, topology_revision="same", pins=["pin"], nets=["net"])
        current = copy.deepcopy(initial)
        current["components"][0]["value"] = "10k"
        require_step(initial, current, dict(value="10k"), 11, 11)
        with self.assertRaises(RuntimeError):
            require_step(initial, current, dict(value="10k"), 12, 11)
        for key, bad in (("complete", False), ("pins", []), ("nets", []), ("topology_revision", "changed")):
            with self.assertRaises(RuntimeError):
                require_step(initial, dict(current, **{key: bad}), dict(value="10k"), 11, 11)
        changed = copy.deepcopy(current)
        changed["components"][0]["footprint"] = "unrequested"
        with self.assertRaises(RuntimeError):
            require_step(initial, changed, dict(value="10k"), 11, 11)


if __name__ == "__main__":
    unittest.main()
