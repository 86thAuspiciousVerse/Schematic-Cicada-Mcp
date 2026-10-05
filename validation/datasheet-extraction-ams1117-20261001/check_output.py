"""Read-only extraction checks plus a generated, disposable index preview.

No knowledge-library or source writes; only this experiment's report directory.
"""
import hashlib
import json
from pathlib import Path
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parent.parent


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def check(output):
    schema = read(ROOT / "knowledge.schema.json")
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    device = read(output / "device.json")
    files = sorted((output / "groups").glob("*.json"))
    assert files, "No knowledge groups produced"
    groups = [(p, read(p)) for p in files]
    errors = []
    for path, item in [(output / "device.json", device), *groups]:
        errors.extend(f"{path.name}:{list(e.path)}: {e.message}" for e in validator.iter_errors(item))
    if errors:
        return {"passed": False, "errors": errors}

    variants = {v["variant_id"] for v in device["variants"]}
    variant_packages = {v["variant_id"]: set(v["packages"]) for v in device["variants"]}
    sources = {s["source_id"]: s for s in device["sources"]}
    group_ids = {g["group_id"] for _, g in groups}
    if len(variants) != len(device["variants"]):
        errors.append("duplicate variant_id")
    if len(sources) != len(device["sources"]):
        errors.append("duplicate source_id")
    if len(group_ids) != len(groups):
        errors.append("duplicate group_id")
    registry = read(PROJECT / ".codex/datasheets.json")
    docs = {d["id"]: d for d in registry["documents"]}
    native = {}
    for source in sources.values():
        docid = source["document_id"]
        if docid not in docs or docid != "ams1117":
            errors.append(f"unexpected source document {docid}")
            continue
        package = PROJECT / docs[docid]["package_dir"]
        paths = list(package.glob("*_content_list_v2.json"))
        assert len(paths) == 1
        native[docid] = read(paths[0])

    def evidence(items, label):
        for item in items:
            source = sources.get(item["source_id"])
            if not source:
                errors.append(f"{label}: unknown source_id")
                continue
            pages = native.get(source["document_id"], [])
            if any(p > len(pages) for p in item["pages"]):
                errors.append(f"{label}: source page out of range")
            for bid in item.get("block_ids", []):
                import re
                match = re.fullmatch(r"p([1-9][0-9]*)b([0-9]+)", bid)
                if not match:
                    errors.append(f"{label}: malformed block_id {bid}")
                    continue
                pi, bi = int(match[1]), int(match[2])
                if pi > len(pages) or bi >= len(pages[pi - 1]):
                    errors.append(f"{label}: nonexistent block_id {bid}")
                if pi not in item["pages"]:
                    errors.append(f"{label}: block page not among evidence pages")

    for v in device["variants"]:
        evidence(v["evidence"], v["variant_id"])
    for p, group in groups:
        gid = group["group_id"]
        if group["device_id"] != device["device_id"]:
            errors.append(f"{gid}: wrong device_id")
        scope = set(group["applies_to"])
        if not scope <= variants:
            errors.append(f"{gid}: unknown applicable variant")
        if not set(group["related_groups"]) <= group_ids:
            errors.append(f"{gid}: dangling related_groups")
        entry_ids = set()
        for field in ("facts", "requirements", "application_notes", "pin_mappings"):
            for item in group.get(field, []):
                evidence(item["evidence"], f"{gid}/{field}")
                if not set(item.get("applies_to", group["applies_to"])) <= scope:
                    errors.append(f"{gid}/{field}: entry expands group applicability")
                if "id" in item:
                    if item["id"] in entry_ids:
                        errors.append(f"{gid}: duplicate entry id {item['id']}")
                    entry_ids.add(item["id"])
                if field == "requirements" and "strength" not in item:
                    errors.append(f"{gid}: requirement missing strength")
                if field == "pin_mappings":
                    for vid in item["applies_to"]:
                        if item["package"] not in variant_packages.get(vid, set()):
                            errors.append(f"{gid}: mapping package {item['package']} is not registered for {vid}")
                    nums = [pin["number"] for pin in item["pins"]]
                    if len(nums) != len(set(nums)):
                        errors.append(f"{gid}: duplicate pin number within mapping")
    if any(p > len(native.get("ams1117", [])) for p in device["coverage"]["reviewed_pages"]):
        errors.append("coverage page out of range")

    return {
        "passed": not errors, "errors": errors,
        "group_count": len(groups), "variant_count": len(variants),
        "input_sha256": {str(p.relative_to(output)): hashlib.sha256(p.read_bytes()).hexdigest()
                         for p in [output / "device.json", *files]},
        "index_preview": {
            "device_id": device["device_id"], "manufacturer": device["manufacturer"],
            "family": device["family"], "aliases": device["aliases"],
            "variants": [{k: v[k] for k in ("variant_id", "part_number", "packages")}
                         for v in device["variants"]], "coverage": device["coverage"],
            "groups": [{k: g[k] for k in ("group_id", "title", "summary", "applies_to", "gaps")}
                       | {"path": str(p.relative_to(output)).replace("\\", "/")}
                       for p, g in groups]
        },
        "limitations": "Structural/source-address checks only, not electrical correctness or evidence entailment."
    }


if __name__ == "__main__":
    result = check(ROOT / "output")
    report = ROOT / "review"
    report.mkdir(exist_ok=True)
    (report / "STRUCTURE.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "index_preview"}, ensure_ascii=False))
    raise SystemExit(0 if result["passed"] else 1)
