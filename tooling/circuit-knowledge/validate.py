"""Read-only structural/reference validation; not electrical certification."""
import argparse
import json
from pathlib import Path

from jsonschema import Draft202012Validator

COLLECTIONS = ("requirements", "blocks", "relations", "parts", "research_needs", "sources", "gaps")
SCHEMA = Path(__file__).with_name("knowledge-map.schema.json")


def issue(code, path, message):
    return {"code": code, "path": path, "message": message}


def pointer(path):
    return "/" + "/".join(str(p).replace("~", "~0").replace("/", "~1") for p in path) if path else ""


def validate(document):
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    errors = [issue("schema", pointer(e.absolute_path), e.message)
              for e in Draft202012Validator(schema).iter_errors(document)]
    warnings = []
    counts = {key: len(document[key]) if isinstance(document, dict)
              and isinstance(document.get(key), list) else None for key in COLLECTIONS}
    if errors:
        return {"valid": False, "errors": errors, "warnings": warnings, "counts": counts}

    def unique(items, path):
        result = {}
        for i, item in enumerate(items):
            if item["id"] in result:
                errors.append(issue("duplicate_id", f"{path}/{i}/id", item["id"]))
            else:
                result[item["id"]] = item
        return result

    tables = {key: unique(document[key], f"/{key}") for key in COLLECTIONS}
    ports = {}
    claims = [(f"/requirements/{i}", claim) for i, claim in enumerate(document["requirements"])]
    for i, block in enumerate(document["blocks"]):
        path = f"/blocks/{i}"
        local_ports = unique(block["ports"], path + "/ports")
        ports.setdefault(block["id"], local_ports)
        claims.extend((f"{path}/design_rules/{j}", c) for j, c in enumerate(block["design_rules"]))
    claim_ids = set()
    for path, claim in claims:
        if claim["id"] in claim_ids:
            # Top-level requirement duplicates were already reported above.
            if "/design_rules/" in path:
                errors.append(issue("duplicate_claim_id", path + "/id", claim["id"]))
        claim_ids.add(claim["id"])

    def refs(values, table, path):
        for i, value in enumerate(values):
            if value not in table:
                errors.append(issue("missing_reference", f"{path}/{i}", value))

    sourced = claims + [(f"/{key}/{i}", item) for key in ("relations", "parts")
                        for i, item in enumerate(document[key])]
    for path, item in sourced:
        refs(item["source_ids"], tables["sources"], path + "/source_ids")
        if item.get("basis") in ("user_required", "user_preferred") and not any(
            tables["sources"].get(s, {}).get("kind") == "user_input" for s in item["source_ids"]
        ):
            errors.append(issue("user_basis_source", path + "/source_ids", "User basis requires user_input."))
    for i, source in enumerate(document["sources"]):
        if source["kind"] in ("document", "web_page", "search_preview") and source["locator"] is None:
            errors.append(issue("source_locator", f"/sources/{i}/locator", "External source requires a locator."))
    for i, block in enumerate(document["blocks"]):
        for field, target in (("requirement_ids", "requirements"), ("part_ids", "parts")):
            refs(block[field], tables[target], f"/blocks/{i}/{field}")
    for i, relation in enumerate(document["relations"]):
        for end in ("from", "to"):
            endpoint = relation[end]
            path = f"/relations/{i}/{end}"
            block = tables["blocks"].get(endpoint["block_id"])
            if block is None:
                errors.append(issue("missing_reference", path + "/block_id", endpoint["block_id"]))
            else:
                if endpoint["port_id"] not in ports[block["id"]]:
                    errors.append(issue("missing_port", path + "/port_id", "Port does not belong to this block."))
                if block["state"] != "included":
                    warnings.append(issue("conditional_relation", path, "Main must review block selection and relation conditions."))
    for i, part in enumerate(document["parts"]):
        if part["state"] == "alternative":
            target = tables["parts"].get(part["alternative_to"])
            if target is None or target["id"] == part["id"] or target["state"] == "alternative":
                errors.append(issue("alternative_target", f"/parts/{i}/alternative_to", "Requires another non-alternative part."))
    for i, need in enumerate(document["research_needs"]):
        if need["part_id"] is not None and need["part_id"] not in tables["parts"]:
            errors.append(issue("missing_reference", f"/research_needs/{i}/part_id", need["part_id"]))
        refs(need["block_ids"], tables["blocks"], f"/research_needs/{i}/block_ids")
    for i, gap in enumerate(document["gaps"]):
        for field, target in (("requirement_ids", "requirements"), ("block_ids", "blocks"), ("part_ids", "parts")):
            refs(gap[field], tables[target], f"/gaps/{i}/{field}")
    return {"valid": not errors, "errors": errors, "warnings": warnings, "counts": counts}


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError(f"Non-finite JSON constant: {value}")


def load_report(path):
    try:
        document = json.loads(Path(path).read_text(encoding="utf-8-sig"),
                              object_pairs_hook=unique_object, parse_constant=reject_constant)
    except (OSError, UnicodeError, ValueError, RecursionError) as exc:
        return {"valid": False, "errors": [issue("input", "", str(exc))], "warnings": [], "counts": {}}
    return validate(document)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", help="Local knowledge_map.json; never modified")
    args = parser.parse_args()
    report = load_report(args.path)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
