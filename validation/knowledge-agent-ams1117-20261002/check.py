"""Read-only checks for this experiment, not a production knowledge validator."""

import json
from pathlib import Path
import sys

from jsonschema import Draft202012Validator


HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
document = json.loads((HERE / "knowledge_map.json").read_text(encoding="utf-8"))
schema = json.loads((PROJECT / "tooling/circuit-knowledge/knowledge-map.schema.json").read_text(encoding="utf-8"))
errors = [f"schema {list(e.absolute_path)}: {e.message}" for e in Draft202012Validator(schema).iter_errors(document)]

if not errors:
    tables = {}
    for name in ("requirements", "blocks", "relations", "parts", "research_needs", "sources", "gaps"):
        rows = document[name]
        tables[name] = {row["id"]: row for row in rows}
        if len(tables[name]) != len(rows):
            errors.append(f"duplicate IDs in {name}")

    def refs(row, field, table):
        for identity in row.get(field, []):
            if identity not in tables[table]:
                errors.append(f"{row['id']}.{field}: missing {identity}")

    claims = list(document["requirements"])
    ports = {}
    for block in document["blocks"]:
        refs(block, "requirement_ids", "requirements")
        refs(block, "part_ids", "parts")
        ports[block["id"]] = {p["id"] for p in block["ports"]}
        if len(ports[block["id"]]) != len(block["ports"]):
            errors.append(f"duplicate ports in {block['id']}")
        claims.extend(block["design_rules"])
    if len({c["id"] for c in claims}) != len(claims):
        errors.append("duplicate claim IDs")

    for row in claims + document["relations"] + document["parts"]:
        refs(row, "source_ids", "sources")
        if row.get("basis") in ("user_required", "user_preferred"):
            if not any(tables["sources"].get(s, {}).get("kind") == "user_input" for s in row["source_ids"]):
                errors.append(f"{row['id']}: user basis without user input")
    for relation in document["relations"]:
        for side in ("from", "to"):
            endpoint = relation[side]
            if endpoint["port_id"] not in ports.get(endpoint["block_id"], set()):
                errors.append(f"{relation['id']}.{side}: missing block/port")
    for need in document["research_needs"]:
        refs(need, "block_ids", "blocks")
        if need["part_id"] is not None and need["part_id"] not in tables["parts"]:
            errors.append(f"{need['id']}: missing part")
    for gap in document["gaps"]:
        for field, target in (("requirement_ids", "requirements"), ("block_ids", "blocks"), ("part_ids", "parts")):
            refs(gap, field, target)
    for part in document["parts"]:
        if part["state"] == "alternative":
            target = tables["parts"].get(part["alternative_to"])
            if target is None or target["id"] == part["id"] or target["state"] == "alternative":
                errors.append(f"{part['id']}: invalid alternative target")
    for source in document["sources"]:
        if source["kind"] in ("document", "web_page", "search_preview") and source["locator"] is None:
            errors.append(f"{source['id']}: missing external locator")

counts = {k: len(document[k]) if isinstance(document, dict) and isinstance(document.get(k), list) else None for k in ("requirements", "blocks", "relations", "parts", "research_needs", "sources", "gaps")}
print(json.dumps({"passed": not errors, "errors": errors, "counts": counts, "scope": "structure and local references only; no source or electrical certification"}, ensure_ascii=False, indent=2))
sys.exit(1 if errors else 0)
