"""Exercise the two real MCP tools against the registered source packages.

Never opens KiCad, edits schematics, sends cloud requests or interprets circuit
facts. Only generated test evidence is written; source hashes are checked.
"""
import argparse
import base64
import hashlib
import json
from pathlib import Path
from topology_mcp_smoke import Client, digest


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--binary", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    out = root / "validation/datasheet-reader-smoke"
    out.mkdir(exist_ok=True)
    registry = json.loads((root / ".codex/datasheets.json").read_text(encoding="utf-8"))
    sources = [root / e["source_pdf"] for e in registry["documents"]]
    sources += [f for e in registry["documents"] for f in (root / e["package_dir"]).rglob("*") if f.is_file()]
    before = {str(f): digest(f) for f in sources}
    client = Client(root, binary=args.binary)
    evidence = {"documents": [], "image_checks": []}
    try:
        client.call("initialize", {"protocolVersion": "2024-11-05", "capabilities": {},
                                   "clientInfo": {"name": "cicada-datasheet-smoke", "version": "1"}})
        catalogue = client.call("tools/list", {})["tools"]
        names = {x["name"] for x in catalogue}
        assert {"datasheet_search", "datasheet_read"} <= names
        reader_names = sorted(n for n in names if n.startswith("datasheet_"))
        assert reader_names == ["datasheet_read", "datasheet_search"]
        evidence["first_tools_list"] = reader_names
        listed = client.tool("datasheet_search", {})
        assert {d["document_id"] for d in listed["documents"]} == {"stm32f103", "ams1117"}

        def find(doc, query, kind, title):
            reply = client.tool("datasheet_search", {"document_id": doc, "query": query, "limit": 30})
            # MinerU may classify a pinout figure as a table/chart. Caption and
            # available asset, not native category, identify the requested figure.
            return next(b for b in reply["hits"] if b["has_image"] and title.lower() in b["title"].lower())

        def image(doc, block, mode, **extra):
            response = client.call("tools/call", {"name": "datasheet_read", "arguments": {
                "document_id": doc, "block_id": block["block_id"], "mode": mode, **extra}})
            assert not response.get("isError"), response
            metadata = json.loads(response["content"][0]["text"])
            images = [i for i in response["content"] if i["type"] == "image"]
            assert len(images) == 1
            raw = base64.b64decode(images[0]["data"], validate=True)
            mime = images[0]["mimeType"]
            assert (mime == "image/jpeg" and raw.startswith(b"\xff\xd8\xff")) or (mime == "image/png" and raw.startswith(b"\x89PNG\r\n\x1a\n"))
            ext = "jpg" if mime == "image/jpeg" else "png"
            filename = f"{doc}-{block['block_id']}-{mode}-p{metadata['page']}.{ext}"
            (out / filename).write_bytes(raw)
            record = {"document_id": doc, "block_id": block["block_id"], "mode": mode,
                      "page": metadata["page"], "mime": mime, "bytes": len(raw),
                      "sha256": hashlib.sha256(raw).hexdigest(), "file": filename}
            if mode == "image":
                source_entry = next(e for e in registry["documents"] if e["id"] == doc)
                asset_ref = metadata["asset_ref"]
                assert digest(root / source_entry["package_dir"] / asset_ref["path"]) == record["sha256"]
                record["asset_ref"] = asset_ref
            evidence["image_checks"].append(record)
            return record

        for doc, query, title in [("stm32f103", "Power supply scheme", "Figure 14"),
                                  ("ams1117", "Basic Adjustable Regulator", "Figure 2")]:
            outline = client.tool("datasheet_search", {"document_id": doc, "limit": 2})
            assert len(outline["hits"]) == 2 and outline["next_offset"] == 2
            second = client.tool("datasheet_search", {"document_id": doc, "offset": 2, "limit": 2})
            assert outline["hits"][0]["block_id"] != second["hits"][0]["block_id"]
            block = find(doc, query, "image", title)
            text = client.tool("datasheet_read", {"document_id": doc, "block_id": block["block_id"]})
            if doc == "stm32f103":
                assert "4.7" in text["text"] and "DD3" in text["text"]
            image(doc, block, "image")
            image(doc, block, "page")
            evidence["documents"].append({"id": doc, "page_count": outline["page_count"],
                "outline_total": outline["total"], "figure_block": block["block_id"], "figure_text_chars": text["total_chars"]})

        table = find("stm32f103", "Medium-density STM32F103xx pin definitions", "table", "Table 5")
        assert [x["page"] for x in table["locations"]] == [28, 29, 30, 31, 32, 33], table
        offset = 0
        pieces = []
        while True:
            part = client.tool("datasheet_read", {"document_id": "stm32f103", "block_id": table["block_id"], "offset": offset, "max_chars":1000})
            assert len(part["text"]) <= 1000
            pieces.append(part["text"])
            if part["next_offset"] is None:
                break
            assert part["next_offset"] > offset
            offset = part["next_offset"]
        full = "".join(pieces)
        assert len(full) == part["total_chars"] and "PA0" in full and "VDD" in full
        source_entry = next(e for e in registry["documents"] if e["id"] == "stm32f103")
        package = root / source_entry["package_dir"]
        v2 = json.loads(next(package.glob("*_content_list_v2.json")).read_text(encoding="utf-8"))
        def spans(v):
            if isinstance(v, str):
                return v
            if isinstance(v, list):
                return " ".join(filter(None, map(spans, v)))
            if isinstance(v, dict):
                return spans(v["content"]) if "content" in v else " ".join(map(spans, v.values()))
            return ""
        content = v2[27][0]["content"]
        expected = spans(content["table_caption"]) + "\n" + content["html"] + "\n" + spans(content["table_footnote"])
        assert full == expected, "paginated read must equal actual source text byte-for-byte"
        first = image("stm32f103", table, "image", page=28)
        continuation = image("stm32f103", table, "image", page=29)
        assert first["sha256"] != continuation["sha256"]
        assert continuation["asset_ref"]["native_ref"]["file"] == "layout.json"
        assert continuation["asset_ref"]["native_ref"]["json_pointer"].startswith("/pdf_info/28/")
        # Independently resolve that layout pointer to verify the page/crop link.
        physical = json.loads((package / "layout.json").read_text(encoding="utf-8"))
        node = physical
        for segment in continuation["asset_ref"]["native_ref"]["json_pointer"].strip("/").split("/"):
            node = node[int(segment)] if isinstance(node, list) else node[segment]
        image_paths = [sp["image_path"] for sub in node["blocks"] for ln in sub.get("lines", []) for sp in ln.get("spans", []) if "image_path" in sp]
        assert continuation["asset_ref"]["path"] in ["images/" + p for p in image_paths]
        for page, bi in [(23, 0), (71, 0)]:
            original = v2[page][bi]["content"]
            actual = client.tool("datasheet_read", {"document_id":"stm32f103","block_id":f"p{page+1}b{bi}"})
            expected_chart = spans(original["chart_caption"]) + "\n" + spans(original.get("content")) + "\n" + spans(original["chart_footnote"])
            assert actual["text"] == expected_chart and actual["title"]
        adc = client.tool("datasheet_search", {"document_id":"stm32f103","query":"ADC12_IN16"})
        assert any(h["block_id"] == "p20b14" for h in adc["hits"])
        physical_text = client.tool("datasheet_read", {"document_id":"stm32f103","block_id":"p29b0"})
        assert physical_text["native_ref"]["file"] == "layout.json" and "PA0" in physical_text["text"]
        evidence["review_regressions"] = {"chart_captions_and_notes":True,"math_comparison_search":True,
            "physical_continuation_read":True,"crop_source_hash_and_layout_link":True,"exact_source_text_roundtrip":True}
        evidence["cross_page_table"] = {"pages": [x["page"] for x in table["locations"]],
            "block_id": table["block_id"], "chunks": len(pieces), "chars":len(full),
            "pagination_roundtrip": True, "separate_page_crops": True}

        for parameters in [{"document_id":"unknown"}, {"document_id":"../../secret"}]:
            client.tool("datasheet_search", parameters, expect_error=True)
        for parameters in [{"document_id":"ams1117","block_id":"missing"},
                           {"document_id":"stm32f103","block_id":table["block_id"],"mode":"page","page":1},
                           {"document_id":"ams1117","block_id":"p1b0","mode":"page","page":999}]:
            client.tool("datasheet_read", parameters, expect_error=True)
        evidence["unknown_documents_blocks_refused"] = True
        assert before == {str(f): digest(f) for f in sources}
        evidence["source_files_unchanged"] = len(before)
        evidence["result"] = "passed"
        (out / "RESULT.json").write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(evidence, ensure_ascii=False))
    finally:
        client.close()


if __name__ == "__main__":
    main()
