"""Read-only JSON roundtrip through an isolated real Konnect MCP process.

Writes only the isolated derived SQLite index and a generated test report.
Never edits research JSON, project-global configuration or a schematic.
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[1]
sys.path.insert(0, str(REPO / "validation"))
from topology_mcp_smoke import Client


def require(ok, detail):
    if not ok:
        raise RuntimeError(detail)


def call(client, name, arguments):
    response = client.call("tools/call", {"name": name, "arguments": arguments})
    require(not response.get("isError"), response)
    return json.loads(response["content"][0]["text"])


def normalized_path(value):
    value = str(value).replace("\\", "/")
    while "//" in value:
        value = value.replace("//", "/")
    if value.startswith("/?/"):
        value = value[3:]
    return value.casefold().rstrip("/")


def read_all(client, arguments):
    chunks = []
    pages = 0
    while True:
        response = call(client, "knowledge_read", arguments)
        require(normalized_path(response["bundle_path"]) == normalized_path(
            ROOT / "library/bundles/st-stm32f103-ds5319-rev18"), "Wrong bundle root")
        chunks.append(response["text"])
        pages += 1
        cursor = response["next_cursor"]
        if cursor is None:
            return json.loads("".join(chunks)), pages
        arguments = {**arguments, "cursor": cursor}


def hashes(bundle):
    return {str(p.relative_to(bundle)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in [bundle / "device.json", *sorted((bundle / "groups").glob("*.json"))]}


def expected_matches(group, device, variant):
    sources = {s["source_id"]: s["variant_ids"] for s in device["sources"]}
    result = {}
    for section in ["facts", "requirements", "application_notes", "pin_mappings"]:
        for i, entry in enumerate(group.get(section, [])):
            a = entry["applicability"]
            if a["scope"] == "unspecified":
                match = "unspecified"
            elif a["scope"] == "variants":
                match = "specified" if variant in a["variant_ids"] else "not_applicable"
            else:
                match = "document_common" if variant in sources[a["source_id"]] else "not_applicable"
            result[f"{section}/{i}"] = match
    return result


def main():
    binary = REPO / "tooling/konnect-build-v20/debug/konnect.exe"
    bundle = ROOT / "library/bundles/st-stm32f103-ds5319-rev18"
    device = json.loads((bundle / "device.json").read_text(encoding="utf-8"))
    expected = {g["group_id"]: g for g in
                (json.loads(p.read_text(encoding="utf-8")) for p in sorted((bundle / "groups").glob("*.json")))}
    require(expected, "No actual groups produced")
    variant = next(v["variant_id"] for v in device["variants"] if v["part_number"] == "STM32F103C8T6")
    before = hashes(bundle)
    config_paths = [REPO / ".codex" / n for n in ["config.toml", "konnect.toml", "datasheets.json", "knowledge.json"]]
    config_before = {str(p): p.read_bytes() if p.exists() else None for p in config_paths}
    query_results = {}
    group_results = []
    client = Client(ROOT / "query-project", binary=binary)
    try:
        client.call("initialize", {"protocolVersion": "2024-11-05", "capabilities": {},
                    "clientInfo": {"name": "stm32-real-knowledge", "version": "1"}})
        for query in ["STM32", "STM32F103", "STM32F103C8", "STM32F103C8T6", "STM32F103C8T7"]:
            result = call(client, "knowledge_search", {"query": query, "limit": 20})
            require(result["invalid_bundle_count"] == 0, result)
            require(normalized_path(result["library_root"]) == normalized_path(ROOT / "library"), "Wrong library root")
            hits = [h for h in result["hits"] if h["device_id"] == device["device_id"]]
            require(len(hits) == 1, result)
            require(hits[0]["candidate_only"] is True, hits[0])
            query_results[query] = result
        key = hits[0]["library_key"]
        index, index_pages = read_all(client, {"library_key": key, "max_chars": 1024})
        actual_index = index["index"]
        require({g["group_id"] for g in actual_index["groups"]} == set(expected), "Incomplete index groups")
        for field in ["device_id", "manufacturer", "family", "aliases", "sources", "coverage"]:
            require(actual_index[field] == device[field], f"Index identity mismatch: {field}")
        require(actual_index["variants"] == [{k: v[k] for k in ["variant_id", "part_number", "packages"]}
                                             for v in device["variants"]], "Index variants mismatch")
        for group_id, group in expected.items():
            result, page_count = read_all(client, {"library_key": key, "group_id": group_id,
                                                  "variant_id": variant, "max_chars": 1024})
            require(result["group"] == group, f"Roundtrip mismatch: {group_id}")
            require(result["device"] == device, "Detail device roundtrip mismatch")
            require(result["target_variant_id"] == variant, "Wrong target variant")
            require(result["applicability_matches"] == expected_matches(group, device, variant),
                    f"Applicability mismatch: {group_id}")
            group_results.append({"group_id": group_id, "pages": page_count,
                                  "applicability_matches": result.get("applicability_matches"),
                                  "json_roundtrip_equal": True})
        require(index_pages > 1 or any(g["pages"] > 1 for g in group_results), "No real pagination tested")
    finally:
        client.close()
        require(hashes(bundle) == before, "Knowledge queries modified authoritative JSON")
        require(config_before == {str(p): p.read_bytes() if p.exists() else None for p in config_paths},
                "Main project configuration changed during library test")
    report = {"passed": True, "real_research_artifacts": True, "production_library_modified": "not_independently_snapshotted",
              "isolated_root_asserted": True, "main_project_configuration_unchanged": True,
              "binary": str(binary), "bundle": str(bundle), "variant_id": variant,
              "binary_sha256": hashlib.sha256(binary.read_bytes()).hexdigest(),
              "queries": query_results, "index": index, "index_pages": index_pages,
              "groups": group_results, "source_json_hashes": before,
              "knowledge_json_unchanged": True,
              "limits": "Schema/index/readback of real generated package. Not source correctness/full reading certification; cross-variant exclusions only covered if package declares such entries."}
    (ROOT / "library-test-result.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"passed": True, "groups": len(group_results), "variant_id": variant,
                      "report": str(ROOT / "library-test-result.json")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
