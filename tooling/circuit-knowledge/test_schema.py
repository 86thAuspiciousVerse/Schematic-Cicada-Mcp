"""Candidate structure tests; no cross-reference or electrical certification."""

import copy
import json
from pathlib import Path
import unittest

from jsonschema import Draft202012Validator


ROOT = Path(__file__).parent
SCHEMA = json.loads((ROOT / "knowledge-map.schema.json").read_text(encoding="utf-8"))
EXAMPLE = json.loads((ROOT / "example.json").read_text(encoding="utf-8"))


class KnowledgeMapSchemaTests(unittest.TestCase):
    def setUp(self):
        self.validator = Draft202012Validator(SCHEMA)
        self.document = copy.deepcopy(EXAMPLE)

    def assertInvalid(self):
        self.assertTrue(list(self.validator.iter_errors(self.document)))

    def test_schema_is_well_formed(self):
        Draft202012Validator.check_schema(SCHEMA)

    def test_functional_relation_example_is_valid(self):
        self.validator.validate(self.document)

    def test_partial_task_with_empty_collections_is_valid(self):
        for key in ("requirements", "blocks", "relations", "parts", "research_needs", "sources", "gaps"):
            self.document[key] = []
        self.validator.validate(self.document)

    def test_missing_conditions_is_rejected(self):
        del self.document["relations"][0]["conditions"]
        self.assertInvalid()

    def test_pin_level_endpoint_field_is_rejected(self):
        self.document["relations"][0]["from"]["pin_number"] = "1"
        self.assertInvalid()

    def test_actual_net_field_is_rejected(self):
        self.document["relations"][0]["net_id"] = "actual-net"
        self.assertInvalid()

    def test_claim_without_source_is_rejected(self):
        self.document["requirements"][0]["source_ids"] = []
        self.assertInvalid()

    def test_blank_identity_is_rejected(self):
        self.document["parts"][0]["part_number"] = "   "
        self.assertInvalid()

    def test_unknown_device_identity_is_valid(self):
        self.assertIsNone(self.document["parts"][0]["part_number"])
        self.validator.validate(self.document)

    def test_placement_status_is_not_research_selection(self):
        self.document["parts"][0]["state"] = "placed"
        self.assertInvalid()

    def test_alternative_requires_target(self):
        self.document["parts"][0]["state"] = "alternative"
        self.assertInvalid()

    def test_alternative_can_target_unresolved_role(self):
        alternative = copy.deepcopy(self.document["parts"][0])
        alternative.update(id="candidate-supply", state="alternative", alternative_to="part-supply")
        self.document["parts"].append(alternative)
        self.validator.validate(self.document)

    def test_non_alternative_cannot_claim_replacement(self):
        self.document["parts"][0]["alternative_to"] = "other-part"
        self.assertInvalid()

    def test_duplicate_reference_in_one_list_is_rejected(self):
        self.document["blocks"][0]["part_ids"] *= 2
        self.assertInvalid()


if __name__ == "__main__":
    unittest.main()
