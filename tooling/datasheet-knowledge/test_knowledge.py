"""Synthetic format tests; these fixtures are not extracted datasheet knowledge."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from knowledge import ROOT, derive_index, match_applicability, validate_bundle


def fixture():
    evidence = [{"source_id": "source-a", "pages": [1], "locator": "synthetic test"}]
    device = {
        "schema_version": "0.2-draft", "device_id": "synthetic", "manufacturer": "fixture",
        "family": "fixture", "aliases": ["fixture"],
        "variants": [{"variant_id": vid, "part_number": vid, "packages": ["package-a"],
                      "evidence": [{**copy.deepcopy(evidence[0]), "source_id": sid}]}
                     for vid, sid in (("part-a", "source-a"), ("part-b", "source-b"))],
        "sources": [{"source_id": "source-a", "document_id": "document-a", "title": "fixture",
                     "revision": None, "variant_ids": ["part-a"]},
                    {"source_id": "source-b", "document_id": "document-b", "title": "fixture",
                     "revision": None, "variant_ids": ["part-b"]}],
        "coverage": {"scope": "synthetic only", "reviewed_pages": [1], "gaps": []}}
    entry = {"id": "fact-a", "statement": "synthetic assertion", "conditions": "test only",
             "evidence": evidence, "applicability": {"scope": "document", "source_id": "source-a"}}
    group = {"schema_version": "0.2-draft", "device_id": "synthetic", "group_id": "group-a",
             "title": "fixture", "summary": "verbatim summary", "related_groups": [], "gaps": [],
             "facts": [entry]}
    return device, group


class KnowledgeTests(unittest.TestCase):
    def setUp(self):
        self.device, self.group = fixture()

    def errors(self):
        return validate_bundle(self.device, [self.group])

    def index(self):
        return derive_index(self.device, [self.group], ["groups/a.json"])

    def test_document_common_is_bound_to_one_source(self):
        self.assertEqual(self.errors(), [])
        self.assertEqual(match_applicability(self.device, self.group["facts"][0], "part-a"), "document_common")
        self.assertEqual(match_applicability(self.device, self.group["facts"][0], "part-b"), "not_applicable")

    def test_specified_scope_and_unknown_target(self):
        self.group["facts"][0]["applicability"] = {"scope": "variants", "variant_ids": ["part-b"]}
        self.group["facts"][0]["evidence"][0]["source_id"] = "source-b"
        self.assertEqual(self.errors(), [])
        self.assertEqual(match_applicability(self.device, self.group["facts"][0], "part-b"), "specified")
        self.assertEqual(match_applicability(self.device, self.group["facts"][0], "part-a"), "not_applicable")
        with self.assertRaises(ValueError):
            match_applicability(self.device, self.group["facts"][0], "part")

    def test_unspecified_is_not_confirmed(self):
        self.group["facts"][0]["applicability"] = {"scope": "unspecified", "note": "Source gives no exact suffix."}
        self.assertEqual(self.errors(), [])
        self.assertEqual(match_applicability(self.device, self.group["facts"][0], "part-b"), "unspecified")
        summary = self.index()["groups"][0]["applicability_summary"]
        self.assertTrue(summary["has_unspecified"])
        self.assertEqual(summary["variant_ids"], [])
        self.assertEqual(summary["document_source_ids"], [])

    def test_mixed_entries_do_not_inherit_group_scope(self):
        for vid in ("part-a", "part-b"):
            entry = copy.deepcopy(self.group["facts"][0])
            entry.update(id=vid, applicability={"scope": "variants", "variant_ids": [vid]})
            entry["evidence"][0]["source_id"] = "source-a" if vid == "part-a" else "source-b"
            self.group["facts"].append(entry)
        self.assertEqual(self.errors(), [])
        summary = self.index()["groups"][0]["applicability_summary"]
        self.assertEqual(summary["variant_ids"], ["part-a", "part-b"])
        self.assertEqual(summary["document_source_ids"], ["source-a"])
        self.assertEqual(match_applicability(self.device, self.group["facts"][1], "part-b"), "not_applicable")

    def test_no_scope_inheritance_or_group_ceiling(self):
        del self.group["facts"][0]["applicability"]
        self.assertTrue(self.errors())
        self.device, self.group = fixture()
        self.group["applies_to"] = ["part-a"]
        self.assertTrue(self.errors())

    def test_unknown_variant_and_prose_are_refused(self):
        for vid in ("unknown", "series described in this datasheet"):
            self.group["facts"][0]["applicability"] = {"scope": "variants", "variant_ids": [vid]}
            self.assertTrue(self.errors())

    def test_scope_fields_cannot_be_mixed(self):
        for scope in ({"scope": "document", "source_id": "source-a", "variant_ids": ["part-a"]},
                      {"scope": "unspecified"},
                      {"scope": "unspecified", "note": ""},
                      {"scope": "variants", "variant_ids": []}):
            self.group["facts"][0]["applicability"] = scope
            self.assertTrue(self.errors())

    def test_document_scope_requires_matching_evidence(self):
        self.group["facts"][0]["applicability"]["source_id"] = "source-b"
        self.assertTrue(self.errors())
        self.group["facts"][0]["applicability"]["source_id"] = "unknown"
        self.assertTrue(self.errors())

    def test_unknown_source_and_source_coverage_refused(self):
        self.device["sources"][0]["variant_ids"] = ["unknown"]
        self.assertTrue(self.errors())
        self.device, self.group = fixture()
        self.group["facts"][0]["evidence"][0]["source_id"] = "unknown"
        self.assertTrue(self.errors())

    def test_specified_scope_and_identity_cannot_cross_source_coverage(self):
        self.group["facts"][0]["applicability"] = {"scope": "variants", "variant_ids": ["part-b"]}
        self.assertTrue(self.errors())
        self.group["facts"][0]["evidence"].append({"source_id": "source-b", "pages": [1], "locator": "fixture"})
        self.assertEqual(self.errors(), [])
        self.device["variants"][1]["evidence"][0]["source_id"] = "source-a"
        self.assertTrue(self.errors())

    def test_unspecified_note_requires_non_whitespace(self):
        for note in ("   ", "\t", "\n", "\u3000"):
            with self.subTest(note=repr(note)):
                self.group["facts"][0]["applicability"] = {"scope": "unspecified", "note": note}
                self.assertTrue(self.errors())

    def test_schema_roles_and_empty_bundle(self):
        self.assertTrue(validate_bundle(self.device, [self.device]))
        self.assertTrue(validate_bundle(self.group, [self.group]))
        self.assertTrue(validate_bundle(self.device, []))

    def test_identity_duplicates_and_dangling_refs(self):
        self.group["device_id"] = "other"
        self.assertTrue(self.errors())
        self.device, self.group = fixture()
        self.group["related_groups"] = ["missing"]
        self.assertTrue(self.errors())
        self.device, self.group = fixture()
        self.group["facts"].append(copy.deepcopy(self.group["facts"][0]))
        self.assertTrue(self.errors())
        self.device, self.group = fixture()
        self.device["variants"].append(copy.deepcopy(self.device["variants"][0]))
        self.assertTrue(self.errors())
        self.device, self.group = fixture()
        self.device["sources"].append(copy.deepcopy(self.device["sources"][0]))
        self.assertTrue(self.errors())
        self.device, self.group = fixture()
        self.assertTrue(validate_bundle(self.device, [self.group, copy.deepcopy(self.group)]))

    def test_requirements_need_strength(self):
        self.group["requirements"] = self.group.pop("facts")
        self.assertTrue(self.errors())
        self.group["requirements"][0]["strength"] = "conditional"
        self.assertEqual(self.errors(), [])

    def test_pin_mapping_requires_exact_package_variants(self):
        mapping = {"package": "package-a", "view": "top", "applicability": {"scope": "variants", "variant_ids": ["part-a"]},
                   "pins": [{"number": "1", "name": "fixture", "function": "fixture"}],
                   "evidence": self.group["facts"][0]["evidence"]}
        self.group["pin_mappings"] = [mapping]
        self.assertEqual(self.errors(), [])
        mapping["package"] = "other-package"
        self.assertTrue(self.errors())
        mapping["package"] = "package-a"
        mapping["pins"].append(copy.deepcopy(mapping["pins"][0]))
        self.assertTrue(self.errors())
        mapping["pins"].pop()
        mapping["applicability"] = {"scope": "variants", "variant_ids": ["part-b"]}
        self.assertTrue(self.errors())
        mapping["evidence"] = [{"source_id": "source-b", "pages": [1], "locator": "fixture"}]
        self.assertEqual(self.errors(), [])
        mapping["applicability"] = {"scope": "document", "source_id": "source-a"}
        self.assertTrue(self.errors())

    def test_index_is_copied_metadata_and_is_rebuildable(self):
        before = copy.deepcopy((self.device, self.group))
        first = self.index()
        second = self.index()
        self.assertEqual(first, second)
        self.assertEqual((self.device, self.group), before)
        self.assertEqual(first["groups"][0]["summary"], self.group["summary"])
        self.assertNotIn("facts", first["groups"][0])
        self.group["summary"] = "updated summary"
        changed = derive_index(self.device, [self.group], ["groups/renamed.json"])
        self.assertEqual(changed["groups"][0]["group_id"], "group-a")
        self.assertEqual(changed["groups"][0]["summary"], "updated summary")
        self.assertEqual(changed["groups"][0]["path"], "groups/renamed.json")

    def test_index_scope_updates_and_preserves_uncertainty(self):
        entry = self.group["facts"][0]
        entry["applicability"] = {"scope": "unspecified", "note": "unresolved"}
        first = self.index()["groups"][0]["applicability_summary"]
        self.assertEqual(first["notes"], ["unresolved"])
        entry["applicability"] = {"scope": "variants", "variant_ids": ["part-b"]}
        entry["evidence"][0]["source_id"] = "source-b"
        second = self.index()["groups"][0]["applicability_summary"]
        self.assertFalse(second["has_unspecified"])
        self.assertEqual(second["notes"], [])
        self.assertEqual(second["variant_ids"], ["part-b"])

    def test_invalid_bundle_cannot_produce_index(self):
        self.group["facts"][0]["applicability"] = {"scope": "variants", "variant_ids": ["unknown"]}
        with self.assertRaises(ValueError):
            self.index()

    def test_old_experiment_is_not_silently_migrated(self):
        self.device["schema_version"] = "0.1-test"
        self.assertTrue(self.errors())

    def test_cli_includes_uppercase_json_on_all_platforms(self):
        with tempfile.TemporaryDirectory() as temp:
            bundle = Path(temp)
            (bundle / "groups").mkdir()
            (bundle / "device.json").write_text(json.dumps(self.device), encoding="utf-8")
            (bundle / "groups/a.JSON").write_text(json.dumps(self.group), encoding="utf-8")
            result = subprocess.run([sys.executable, str(ROOT / "knowledge.py"), str(bundle)], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(len(json.loads(result.stdout)["index_preview"]["groups"]), 1)

    def test_cli_is_read_only_and_reports_failure(self):
        with tempfile.TemporaryDirectory() as temp:
            bundle = Path(temp)
            (bundle / "groups").mkdir()
            for path, value in ((bundle / "device.json", self.device), (bundle / "groups/a.json", self.group)):
                path.write_text(json.dumps(value), encoding="utf-8")
            before = {p.name: p.read_bytes() for p in bundle.rglob("*.json")}
            result = subprocess.run([sys.executable, str(ROOT / "knowledge.py"), str(bundle)], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(json.loads(result.stdout)["passed"])
            self.assertEqual(before, {p.name: p.read_bytes() for p in bundle.rglob("*.json")})
            (bundle / "device.json").write_text("{", encoding="utf-8")
            result = subprocess.run([sys.executable, str(ROOT / "knowledge.py"), str(bundle)], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(result.returncode, 1)
            self.assertFalse(json.loads(result.stdout)["passed"])


if __name__ == "__main__":
    unittest.main()
