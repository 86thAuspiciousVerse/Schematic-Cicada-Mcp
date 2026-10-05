"""Synthetic structure checks, not datasheet facts or extraction fixtures."""
import json
import tempfile
import unittest
from pathlib import Path
from check_output import check


class Checks(unittest.TestCase):
    def fixture(self, root):
        ev = [{"source_id": "source", "pages": [1], "locator": "fixture",
               "block_ids": ["p1b23"]}]
        device = {"schema_version": "0.1-test", "device_id": "fixture-device",
                  "manufacturer": "fixture", "family": "fixture", "aliases": [],
                  "variants": [{"variant_id": "fixture-part", "part_number": "fixture-part",
                                "packages": [], "evidence": ev}],
                  "sources": [{"source_id": "source", "document_id": "ams1117",
                               "title": "fixture", "revision": None}],
                  "coverage": {"scope": "fixture", "reviewed_pages": [1], "gaps": []}}
        group = {"schema_version": "0.1-test", "device_id": "fixture-device", "group_id": "g",
                 "title": "fixture", "summary": "fixture", "applies_to": ["fixture-part"],
                 "related_groups": [], "gaps": [],
                 "facts": [{"id": "f", "statement": "fixture", "conditions": "fixture", "evidence": ev}]}
        (root / "groups").mkdir()
        return device, group

    def result(self, mutate=None):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            device, group = self.fixture(root)
            if mutate:
                mutate(device, group)
            (root / "device.json").write_text(json.dumps(device), encoding="utf-8")
            (root / "groups/g.json").write_text(json.dumps(group), encoding="utf-8")
            return check(root)

    def test_valid_and_derived_index(self):
        result = self.result()
        self.assertTrue(result["passed"], result)
        preview = result["index_preview"]["groups"][0]
        self.assertEqual(preview["summary"], "fixture")
        self.assertEqual(preview["path"], "groups/g.json")
        self.assertNotIn("facts", preview)

    def test_unknown_variant_refused(self):
        self.assertFalse(self.result(lambda d, g: g.update(applies_to=["unknown"]))["passed"])

    def test_bad_source_location_refused(self):
        self.assertFalse(self.result(lambda d, g: g["facts"][0]["evidence"][0].update(pages=[999]))["passed"])

    def test_wrong_device_and_unknown_fields_refused(self):
        self.assertFalse(self.result(lambda d, g: g.update(device_id="other"))["passed"])
        self.assertFalse(self.result(lambda d, g: g.update(publish=True))["passed"])

    def test_pin_mapping_requires_registered_package(self):
        def mapping(device, group, package):
            device["variants"][0]["packages"] = ["SOT-223"]
            group["pin_mappings"] = [{"package": package, "view": "fixture",
                                      "applies_to": ["fixture-part"],
                                      "pins": [{"number": "1", "name": "fixture", "function": "fixture"}],
                                      "evidence": group["facts"][0]["evidence"]}]
        self.assertTrue(self.result(lambda d, g: mapping(d, g, "SOT-223"))["passed"])
        self.assertFalse(self.result(lambda d, g: mapping(d, g, "TO-252"))["passed"])


if __name__ == "__main__":
    unittest.main()
