"""Candidate format checks and index derivation; no KB, publishing or LLM calls."""
import argparse
import json
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent
SCHEMA_PATH = ROOT.parents[1] / "community/Konnect/crates/konnect-core/src/tools/datasheet/knowledge.schema.json"
FIELDS = ("facts", "requirements", "application_notes", "pin_mappings")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def entries(group):
    for field in FIELDS:
        for index, entry in enumerate(group.get(field, [])):
            yield f"{field}/{index}", entry


def validate_bundle(device, groups):
    """Check structure/references, not electrical applicability or PDF entailment."""
    schema = read_json(SCHEMA_PATH)
    Draft202012Validator.check_schema(schema)
    errors = []
    for label, item, kind in [("device", device, "device"),
                              *[(f"groups/{i}", g, "group") for i, g in enumerate(groups)]]:
        validator = Draft202012Validator({"$ref": f"#/$defs/{kind}", "$defs": schema["$defs"]})
        errors.extend(f"{label}/{list(e.path)}: {e.message}" for e in validator.iter_errors(item))
    if not groups:
        errors.append("no knowledge groups")
    if errors:
        return errors

    variants = {v["variant_id"]: v for v in device["variants"]}
    sources = {s["source_id"]: s for s in device["sources"]}
    group_ids = {g["group_id"] for g in groups}
    for label, values in [("variant_id", [v["variant_id"] for v in device["variants"]]),
                          ("source_id", [s["source_id"] for s in device["sources"]]),
                          ("group_id", [g["group_id"] for g in groups])]:
        if len(values) != len(set(values)):
            errors.append(f"duplicate {label}")
    for source in sources.values():
        if not set(source["variant_ids"]) <= variants.keys():
            errors.append(f"{source['source_id']}: unknown covered variant")

    def evidence(items, label):
        for item in items:
            if item["source_id"] not in sources:
                errors.append(f"{label}: unknown evidence source {item['source_id']}")

    def evidence_variants(items):
        return {vid for item in items if item["source_id"] in sources
                for vid in sources[item["source_id"]]["variant_ids"]}

    for variant in variants.values():
        evidence(variant["evidence"], variant["variant_id"])
        if variant["variant_id"] not in evidence_variants(variant["evidence"]):
            errors.append(f"{variant['variant_id']}: identity evidence does not cover variant")
    for group in groups:
        gid = group["group_id"]
        if group["device_id"] != device["device_id"]:
            errors.append(f"{gid}: wrong device_id")
        if not set(group["related_groups"]) <= group_ids:
            errors.append(f"{gid}: dangling related_groups")
        seen_ids = set()
        for locator, entry in entries(group):
            label = f"{gid}/{locator}"
            evidence(entry["evidence"], label)
            if "id" in entry:
                if entry["id"] in seen_ids:
                    errors.append(f"{label}: duplicate entry id {entry['id']}")
                seen_ids.add(entry["id"])
            applicability = entry["applicability"]
            if applicability["scope"] == "document":
                sid = applicability["source_id"]
                if sid not in sources:
                    errors.append(f"{label}: unknown applicability source {sid}")
                if sid not in {ev["source_id"] for ev in entry["evidence"]}:
                    errors.append(f"{label}: document scope lacks evidence from {sid}")
            elif applicability["scope"] == "variants":
                if not set(applicability["variant_ids"]) <= variants.keys():
                    errors.append(f"{label}: unknown applicable variant")
                if not set(applicability["variant_ids"]) <= evidence_variants(entry["evidence"]):
                    errors.append(f"{label}: applicable variants outside evidence source coverage")
            if locator.startswith("pin_mappings/"):
                for vid in applicability["variant_ids"]:
                    if vid in variants and entry["package"] not in variants[vid]["packages"]:
                        errors.append(f"{label}: package {entry['package']} not registered for {vid}")
                nums = [pin["number"] for pin in entry["pins"]]
                if len(nums) != len(set(nums)):
                    errors.append(f"{label}: duplicate pin number")
    return errors


def match_applicability(device, entry, variant_id):
    """Metadata match only. Caller must validate the bundle; no fuzzy identity match."""
    if variant_id not in {v["variant_id"] for v in device["variants"]}:
        raise ValueError(f"Unknown target variant: {variant_id}")
    scope = entry["applicability"]
    if scope["scope"] == "unspecified":
        return "unspecified"
    if scope["scope"] == "variants":
        return "specified" if variant_id in scope["variant_ids"] else "not_applicable"
    source = next(s for s in device["sources"] if s["source_id"] == scope["source_id"])
    return "document_common" if variant_id in source["variant_ids"] else "not_applicable"


def derive_index(device, groups, paths):
    """Summaries copied verbatim; aggregation is candidate discovery, not group permission."""
    errors = validate_bundle(device, groups)
    if errors:
        raise ValueError("Invalid knowledge bundle: " + "; ".join(errors))
    if len(groups) != len(paths):
        raise ValueError("One relative path is required per group")
    result = {k: device[k] for k in ("schema_version", "device_id", "manufacturer", "family", "aliases", "coverage")}
    result["variants"] = [{k: v[k] for k in ("variant_id", "part_number", "packages")} for v in device["variants"]]
    result["sources"] = [{k: s[k] for k in ("source_id", "document_id", "variant_ids")} for s in device["sources"]]
    result["groups"] = []
    for group, path in sorted(zip(groups, paths), key=lambda pair: pair[0]["group_id"]):
        variants, documents, notes = set(), set(), set()
        unspecified = False
        for _, entry in entries(group):
            scope = entry["applicability"]
            if scope["scope"] == "variants":
                variants.update(scope["variant_ids"])
            elif scope["scope"] == "document":
                documents.add(scope["source_id"])
            else:
                unspecified = True
            if "note" in scope:
                notes.add(scope["note"])
        summary = {k: group[k] for k in ("group_id", "title", "summary", "related_groups", "gaps")}
        summary.update(path=path, applicability_summary={
            "variant_ids": sorted(variants), "document_source_ids": sorted(documents),
            "has_unspecified": unspecified, "notes": sorted(notes)})
        result["groups"].append(summary)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path, help="Folder containing device.json and groups/*.json")
    args = parser.parse_args()
    try:
        device = read_json(args.bundle / "device.json")
        files = sorted(p for p in (args.bundle / "groups").iterdir() if p.suffix.lower() == ".json")
        groups = [read_json(p) for p in files]
        errors = validate_bundle(device, groups)
        result = {"passed": not errors, "errors": errors,
                  "limitations": "Structure and references only; no PDF address, source entailment or electrical verification."}
        if not errors:
            result["index_preview"] = derive_index(device, groups, [p.relative_to(args.bundle).as_posix() for p in files])
    except (OSError, ValueError) as error:
        result = {"passed": False, "errors": [str(error)]}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
