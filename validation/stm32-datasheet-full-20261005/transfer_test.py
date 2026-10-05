"""Real JSON import -> MCP discovery -> restart/cross-project readback.

One-shot test, refusing preexisting destination files. No formal-library writes.
"""
import hashlib
import json
import shutil
from pathlib import Path
from library_test import Client, REPO, call, expected_matches, hashes, normalized_path, require

ROOT = Path(__file__).resolve().parent
TEST = ROOT / "transfer-test"
STORE = TEST / "store"
SOURCE = ROOT / "library/bundles/st-stm32f103-ds5319-rev18"
DEST = STORE / "bundles/st-stm32f103-ds5319-rev18"
BINARY = REPO / "tooling/konnect-build-v20/debug/konnect.exe"


def connect(project):
    c = Client(project, binary=BINARY)
    try:
        c.call("initialize", {"protocolVersion": "2024-11-05", "capabilities": {},
                              "clientInfo": {"name": "knowledge-transfer", "version": "1"}})
    except BaseException:
        c.close()
        raise
    return c


def search(c, query):
    r = call(c, "knowledge_search", {"query": query, "limit": 20})
    require(normalized_path(r["library_root"]) == normalized_path(STORE), "Not isolated store")
    require(r["invalid_bundle_count"] == 0 and not r["diagnostics"], r)
    return r


def read(c, args):
    chunks = []
    pages = 0
    seen = set()
    while True:
        r = call(c, "knowledge_read", args)
        require(normalized_path(r["bundle_path"]) == normalized_path(DEST), "Wrong bundle")
        chunks.append(r["text"])
        pages += 1
        cursor = r["next_cursor"]
        if cursor is None:
            return json.loads("".join(chunks)), pages
        require(cursor not in seen, "Cursor repeated")
        seen.add(cursor)
        args = {**args, "cursor": cursor}


def main():
    require(not STORE.exists(), "Receiving store already exists; requires a fresh store")
    require(not DEST.exists() and not (TEST / "pulled").exists(), "One-shot destinations already exist; not overwriting")
    source_before = hashes(SOURCE)
    config_paths = [REPO / ".codex" / n for n in ["config.toml", "knowledge.json", "konnect.toml", "datasheets.json"]]
    config_before = {str(p): p.read_bytes() if p.exists() else None for p in config_paths}
    device = json.loads((SOURCE / "device.json").read_text(encoding="utf-8"))
    variant = "STM32F103C8T6"
    expected_groups = {json.loads(p.read_text(encoding="utf-8"))["group_id"]: p for p in (SOURCE / "groups").glob("*.json")}
    report = {"passed": False, "isolated_store": str(STORE), "source_bundle": str(SOURCE),
              "binary_sha256": hashlib.sha256(BINARY.read_bytes()).hexdigest(), "group_reads": []}
    a = b = None
    try:
        a = connect(TEST / "project-a")
        report["empty_search"] = search(a, "STM32")
        require(report["empty_search"]["total"] == 0, "Store not empty")
        (DEST / "groups").mkdir(parents=True)
        for p in [SOURCE / "device.json", *sorted((SOURCE / "groups").glob("*.json"))]:
            target = DEST / p.relative_to(SOURCE)
            require(not target.exists(), "Import would overwrite")
            shutil.copy2(p, target)
        require(hashes(DEST) == source_before, "Import not byte-identical")
        report["imported_json_files"] = len(source_before)
        report["discovery"] = {q: search(a, q) for q in ["STM32", "STM32F103", "STM32F103C8T7"]}
        for r in report["discovery"].values():
            require(r["total"] == 1 and r["hits"][0]["candidate_only"], r)
            require(r["hits"][0]["device_id"] == device["device_id"], "Wrong identity")
            require(r["hits"][0]["variants"] == [{k: v[k] for k in ["variant_id", "part_number", "packages"]}
                                                    for v in device["variants"]], "Wrong precise variants")
        key = report["discovery"]["STM32"]["hits"][0]["library_key"]
        require((STORE / ".index.sqlite3").is_file(), "No derived persistent index")
        a.close()
        a = None
        b = connect(TEST / "project-b")
        report["fresh_process_search"] = search(b, "STM32F103")
        require(report["fresh_process_search"]["hits"][0]["library_key"] == key, "Key changed across projects/processes")
        index, pages = read(b, {"library_key": key, "max_chars": 1024})
        require({g["group_id"] for g in index["index"]["groups"]} == set(expected_groups), "Incomplete index")
        report["index_pages"] = pages
        pulled = TEST / "pulled"
        (pulled / "groups").mkdir(parents=True)
        for gid, path in sorted(expected_groups.items()):
            expected = json.loads(path.read_text(encoding="utf-8"))
            body, pages = read(b, {"library_key": key, "group_id": gid, "variant_id": variant, "max_chars": 1024})
            require(body["device"] == device and body["group"] == expected, "Pulled JSON differs")
            require(body["target_variant_id"] == variant, "Wrong variant")
            require(body["applicability_matches"] == expected_matches(expected, device, variant), "Wrong applicability")
            (pulled / "groups" / path.name).write_text(json.dumps(body["group"], ensure_ascii=False, indent=2), encoding="utf-8")
            report["group_reads"].append({"group_id": gid, "pages": pages, "equal_to_source": True})
        (pulled / "device.json").write_text(json.dumps(device, ensure_ascii=False, indent=2), encoding="utf-8")
        rejected = b.call("tools/call", {"name": "knowledge_read", "arguments": {"library_key": key,
                          "group_id": next(iter(expected_groups)), "variant_id": "STM32F103C8T7"}})
        require(rejected.get("isError") is True, "Undeclared variant not refused")
        error_text = " ".join(c.get("text", "") for c in rejected.get("content", []) if c.get("type") == "text")
        require("unknown exact variant_id" in error_text, "Refusal was not a variant identity error")
        report["undeclared_variant_error_response"] = rejected
        report["undeclared_variant_refused"] = True
        report["fresh_process_all_groups_read"] = True
        report["passed"] = True
    finally:
        for c in [a, b]:
            if c:
                c.close()
        require(hashes(SOURCE) == source_before, "Original research JSON changed")
        require(config_before == {str(p): p.read_bytes() if p.exists() else None for p in config_paths}, "Main configuration changed")
        if DEST.exists():
            require(hashes(DEST) == source_before, "Receiving store JSON changed")
    report["source_and_imported_json_unchanged"] = True
    report["main_project_configuration_unchanged"] = True
    report["no_publish_or_manual_index"] = True
    report["scope"] = "Real package import/search/read through isolated MCP; no formal shared library import or electrical certification"
    (TEST / "result.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"passed": True, "imported_json_files": len(source_before), "groups_pulled": len(report["group_reads"]),
                      "report": str(TEST / "result.json")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
