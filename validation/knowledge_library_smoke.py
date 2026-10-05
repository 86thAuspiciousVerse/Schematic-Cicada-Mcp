"""Isolated stdio tests. All knowledge is synthetic and temporary, never imported."""
import argparse
import json
import tempfile
from pathlib import Path
from topology_mcp_smoke import Client


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")


def call(client, name, args, error=False):
    result = client.call("tools/call", {"name": name, "arguments": args})
    require(bool(result.get("isError")) == error, result)
    return result if error else json.loads(result["content"][0]["text"])


def connect(project, library, binary):
    save(project / ".codex/knowledge.json", {"root": str(library)})
    (project / ".codex/konnect.toml").write_text(
        'transport="stdio"\nauto_load_toolsets=false\neager_toolsets=false\n'
        'startup_toolsets=["datasheet"]\nproject_dir=' + json.dumps(str(project)) + "\n", encoding="utf-8")
    client = Client(project, binary=binary)
    client.call("initialize", {"protocolVersion": "2024-11-05", "capabilities": {},
                             "clientInfo": {"name": "knowledge-smoke", "version": "1"}})
    names = {t["name"] for t in client.call("tools/list", {})["tools"]}
    require({"knowledge_search", "knowledge_read", "datasheet_search", "datasheet_read"} <= names, names)
    return client


def full_read(client, args):
    text = ""
    while True:
        page = call(client, "knowledge_read", args)
        text += page["text"]
        if page["next_cursor"] is None:
            return json.loads(text)
        args = {**args, "cursor": page["next_cursor"]}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    binary = args.binary.resolve()
    checks = []
    with tempfile.TemporaryDirectory(prefix="cicada-knowledge-") as temp:
        root = Path(temp)
        library = root / "shared"
        evidence = [{"source_id": "s", "pages": [1], "locator": "synthetic test"}]
        device = {"schema_version": "0.2-draft", "device_id": "synthetic", "manufacturer": "Fixture",
                  "family": "AMS1117", "aliases": ["AMS1117"],
                  "variants": [{"variant_id": "fixed-3.3", "part_number": "AMS1117-3.3", "packages": ["SOT223"], "evidence": evidence}],
                  "sources": [{"source_id": "s", "document_id": "synthetic", "title": "fixture", "revision": None, "variant_ids": ["fixed-3.3"]}],
                  "coverage": {"scope": "synthetic only", "reviewed_pages": [1], "gaps": []}}
        group = {"schema_version": "0.2-draft", "device_id": "synthetic", "group_id": "power", "title": "测试",
                 "summary": "不可用于电路设计", "related_groups": [], "gaps": [],
                 "facts": [{"id": "f", "statement": "合成测试", "conditions": "test", "evidence": evidence,
                            "applicability": {"scope": "unspecified", "note": "test only"}}]}
        bundle = library / "bundles/synthetic"
        save(bundle / "device.json", device)
        save(bundle / "groups/power.json", group)
        before = (bundle / "device.json").read_bytes()
        first = connect(root / "project-a", library, binary)
        second = None
        try:
            hit = call(first, "knowledge_search", {"query": "ams1117"})["hits"][0]
            key = hit["library_key"]
            require(hit["candidate_only"] and hit["groups"][0]["has_unspecified"], hit)
            require(call(first, "knowledge_search", {"query": "ams1118"})["total"] == 1, "fuzzy discovery")
            require(call(first, "knowledge_search", {"query": "stm32"})["total"] == 0, "wrong family")
            checks.append("precise identities with fuzzy discovery")
            second = connect(root / "project-b", library, binary)
            require(call(second, "knowledge_search", {"query": "ams1117"})["hits"][0]["library_key"] == key, "cross-project key")
            body = full_read(second, {"library_key": key, "group_id": "power", "variant_id": "fixed-3.3", "max_chars": 31})
            require(body["applicability_matches"]["facts/0"] == "unspecified", body)
            require(body["group"] == group, "unicode pagination round trip")
            checks.append("two independent projects/processes share JSON library")
            call(first, "knowledge_read", {"library_key": key, "variant_id": "AMS1117"}, error=True)
            call(first, "knowledge_search", {"workspace": "anything"}, error=True)
            call(first, "knowledge_read", {"library_key": "../../device.json"}, error=True)
            checks.append("schema and opaque lookup refusals")
            page = call(first, "knowledge_read", {"library_key": key, "group_id": "power", "max_chars": 10})
            group["summary"] = "updated synthetic"
            save(bundle / "groups/power.json", group)
            call(second, "knowledge_read", {"library_key": key, "group_id": "power", "cursor": page["next_cursor"]}, error=True)
            require(full_read(second, {"library_key": key, "group_id": "power"})["group"] == group, "fresh detail")
            checks.append("JSON edits refresh and stale cursors refuse")
            (library / ".index.sqlite3").unlink()
            require(call(first, "knowledge_search", {"query": "ams1117"})["hits"][0]["library_key"] == key, "index rebuild")
            require((bundle / "device.json").read_bytes() == before, "source file unchanged")
            checks.append("SQLite rebuild does not modify authoritative JSON")
            (library / ".index.sqlite3").write_bytes(b"damaged synthetic cache")
            fallback = call(second, "knowledge_search", {})
            require(fallback["total"] == 1 and fallback["index_warning"], fallback)
            require(full_read(first, {"library_key": key, "group_id": "power"})["group"] == group, "read despite broken cache")
            require((library / ".index.sqlite3").read_bytes() == b"damaged synthetic cache", "damaged cache preserved")
            (library / ".index.sqlite3").unlink()
            checks.append("damaged cache uses fresh in-memory index without deleting files")
            (bundle / "groups/power.json").write_text("{", encoding="utf-8")
            result = call(second, "knowledge_search", {"query": "ams1117"})
            require(result["total"] == 0 and result["invalid_bundle_count"] == 1, result)
            call(first, "knowledge_read", {"library_key": key}, error=True)
            save(bundle / "groups/power.json", group)
            require(call(first, "knowledge_search", {})["total"] == 1, "recovery")
            (bundle / "groups/power.json").unlink()
            require(call(second, "knowledge_search", {})["total"] == 0, "deleted group")
            checks.append("corrupt/deleted bundles excluded without stale fallback")
        finally:
            first.close()
            if second:
                second.close()
    report = {"passed": True, "binary": str(binary), "synthetic_only": True, "checks": checks,
              "production_library_modified": False, "kicad_required": False}
    if args.report:
        save(args.report, report)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
