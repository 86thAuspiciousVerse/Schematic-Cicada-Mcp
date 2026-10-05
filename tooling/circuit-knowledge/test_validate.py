import copy
import json
import hashlib
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

from validate import load_report, validate

HERE = Path(__file__).parent


class ReferenceTests(unittest.TestCase):
    def setUp(self):
        self.map = json.loads((HERE / "example.json").read_text(encoding="utf-8"))

    def assert_code(self, code):
        report = validate(self.map)
        self.assertFalse(report["valid"])
        self.assertIn(code, [e["code"] for e in report["errors"]])

    def assert_missing(self, path):
        report = validate(self.map)
        self.assertFalse(report["valid"])
        self.assertIn(("missing_reference", path), [(e["code"], e["path"]) for e in report["errors"]])

    def test_valid(self):
        self.assertTrue(validate(self.map)["valid"])

    def test_partial(self):
        for key in ("requirements", "blocks", "relations", "parts", "research_needs", "sources", "gaps"):
            self.map[key] = []
        self.assertTrue(validate(self.map)["valid"])

    def test_invalid_shapes(self):
        for value in (None, [], {}, {**self.map, "blocks": None}):
            with self.subTest(value=value):
                self.assertFalse(validate(value)["valid"])

    def test_collection_duplicates(self):
        for key in ("requirements", "blocks", "relations", "parts", "research_needs", "sources", "gaps"):
            original = copy.deepcopy(self.map)
            self.map[key].append(copy.deepcopy(self.map[key][0]))
            with self.subTest(key=key):
                self.assert_code("duplicate_id")
            self.map = original

    def test_duplicate_claim(self):
        self.map["blocks"][0]["design_rules"][0]["id"] = "req-power"
        self.assert_code("duplicate_claim_id")

    def test_duplicate_ports(self):
        self.map["blocks"][0]["ports"] *= 2
        self.assert_code("duplicate_id")

    def test_port_ids_local(self):
        self.map["blocks"][1]["ports"][0]["id"] = "out"
        self.map["relations"][0]["to"]["port_id"] = "out"
        self.assertTrue(validate(self.map)["valid"])

    def test_missing_sources(self):
        for path, item in (("/requirements/0", self.map["requirements"][0]),
                           ("/blocks/0/design_rules/0", self.map["blocks"][0]["design_rules"][0]),
                           ("/relations/0", self.map["relations"][0]), ("/parts/0", self.map["parts"][0])):
            previous = item["source_ids"]
            item["source_ids"] = ["missing"]
            with self.subTest(path=path):
                self.assert_missing(path + "/source_ids/0")
            item["source_ids"] = previous

    def test_user_basis(self):
        self.map["requirements"][0]["source_ids"] = ["src-reasoning"]
        self.assert_code("user_basis_source")

    def test_external_locator(self):
        for kind in ("document", "web_page", "search_preview"):
            self.map["sources"][1]["kind"] = kind
            with self.subTest(kind=kind):
                self.assert_code("source_locator")

    def test_block_refs(self):
        for field in ("requirement_ids", "part_ids"):
            previous = self.map["blocks"][0][field]
            self.map["blocks"][0][field] = ["missing"]
            with self.subTest(field=field):
                self.assert_missing(f"/blocks/0/{field}/0")
            self.map["blocks"][0][field] = previous

    def test_endpoint_block(self):
        self.map["relations"][0]["from"]["block_id"] = "missing"
        self.assert_code("missing_reference")

    def test_port_membership(self):
        self.map["relations"][0]["from"]["port_id"] = "in"
        self.assert_code("missing_port")

    def test_conditional_warning(self):
        for state in ("optional", "excluded", "unresolved"):
            self.map["blocks"][0]["state"] = state
            report = validate(self.map)
            self.assertTrue(report["valid"])
            self.assertEqual(report["warnings"][0]["code"], "conditional_relation")

    def test_alternatives(self):
        candidate = copy.deepcopy(self.map["parts"][0])
        candidate.update(id="candidate", state="alternative", alternative_to="part-supply")
        self.map["parts"].append(candidate)
        self.assertTrue(validate(self.map)["valid"])
        for target in ("missing", "candidate"):
            candidate["alternative_to"] = target
            self.assert_code("alternative_target")
        candidate["alternative_to"] = "part-supply"
        self.map["parts"][0].update(state="alternative", alternative_to="candidate")
        self.assert_code("alternative_target")

    def test_research_refs(self):
        need = self.map["research_needs"][0]
        previous = need["part_id"]
        need["part_id"] = "missing"
        self.assert_missing("/research_needs/0/part_id")
        need["part_id"] = previous
        need["block_ids"] = ["missing"]
        self.assert_missing("/research_needs/0/block_ids/0")

    def test_gap_refs(self):
        for field in ("requirement_ids", "block_ids", "part_ids"):
            previous = self.map["gaps"][0][field]
            self.map["gaps"][0][field] = ["missing"]
            with self.subTest(field=field):
                self.assert_missing(f"/gaps/0/{field}/0")
            self.map["gaps"][0][field] = previous

    def test_invalid_json(self):
        for raw in ('{"x":1,"x":2}', '{', '{"x":NaN}', '{"x":Infinity}'):
            with self.subTest(raw=raw), patch.object(Path, "read_text", return_value=raw):
                self.assertEqual(load_report("unused")["errors"][0]["code"], "input")

    def test_unreadable(self):
        with patch.object(Path, "read_text", side_effect=OSError("unreadable")):
            self.assertFalse(load_report("unused")["valid"])

    def test_deep_json(self):
        with patch.object(Path, "read_text", return_value="[" * 10000 + "0" + "]" * 10000):
            self.assertEqual(load_report("unused")["errors"][0]["code"], "input")

    def test_historical_map(self):
        path = HERE.parent.parent / "validation/knowledge-agent-ams1117-20261002/knowledge_map.json"
        self.assertTrue(load_report(path)["valid"])

    def test_cli_read_only(self):
        path = HERE / "example.json"
        before = hashlib.sha256(path.read_bytes()).digest()
        run = subprocess.run([sys.executable, str(HERE / "validate.py"), str(path)],
                             capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertTrue(json.loads(run.stdout)["valid"])
        self.assertEqual(hashlib.sha256(path.read_bytes()).digest(), before)

    def test_cli_missing_file(self):
        run = subprocess.run([sys.executable, str(HERE / "validate.py"), str(HERE / "not-present.json")],
                             capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(run.returncode, 1, run.stderr)
        self.assertEqual(json.loads(run.stdout)["errors"][0]["code"], "input")

    def test_cli_usage(self):
        run = subprocess.run([sys.executable, str(HERE / "validate.py")], capture_output=True)
        self.assertEqual(run.returncode, 2)


if __name__ == "__main__":
    unittest.main()
