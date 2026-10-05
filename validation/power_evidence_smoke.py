"""Read-only power evidence checks; never edit/save/select/ACK a user's graph."""
import argparse
import json
import shutil
import tempfile
from pathlib import Path
from topology_mcp_smoke import Client, digest


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--saved", type=Path, required=True, help="Valid saved source to copy; original is never edited")
    parser.add_argument("--live", type=Path)
    options = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    client = Client(root, binary=options.binary)
    try:
        client.call("initialize", {"protocolVersion": "2024-11-05", "capabilities": {},
                                  "clientInfo": {"name": "power-evidence-read-only", "version": "1"}})
        catalog = client.call("tools/list", {})["tools"]
        schema = next(t["inputSchema"] for t in catalog if t["name"] == "cicada_edit_design_annotation")
        assert "power_symbol_field" in schema["properties"]["dependencies"]["items"]["properties"]["kind"]["enum"]
        fixture = options.saved.resolve()
        original = digest(fixture)
        with tempfile.TemporaryDirectory(prefix="cicada-power-evidence-") as temporary:
            path = Path(temporary) / fixture.name
            shutil.copyfile(fixture, path)
            before = digest(path)
            view = client.tool("get_schematic_topology", {"schematic": str(path), "source": "file"})
            assert view["complete"] and view["power_symbols"], view
            assert all(p["connected_pins"] is None for p in view["power_symbols"])
            assert not ({p["uuid"] for p in view["power_symbols"]} & {c["uuid"] for c in view["components"]})
            assert digest(path) == before
            result = {"file": {"symbols": view["power_symbols"], "attachment": "unknown", "source_unchanged": True}}
        assert digest(fixture) == original
        if options.live:
            before = digest(options.live)
            view = client.tool("get_schematic_topology", {"schematic": str(options.live), "source": "live"})
            assert view["complete"] and view["power_symbols"], view
            ordinary = {(p["id"]["symbol_uuid"], p["id"]["unit"], p["id"]["number"]) for p in view["pins"]}
            for power in view["power_symbols"]:
                if power["connected_pins"] is not None:
                    assert all((p["symbol_uuid"], p["unit"], p["number"]) in ordinary for p in power["connected_pins"])
            assert digest(options.live) == before
            result["live"] = {"components": len(view["components"]), "nets": len(view["nets"]),
                              "symbols": view["power_symbols"], "source_file_unchanged": True}
        print(json.dumps({"result": "passed", "observations": result, "no_ack_or_annotation_mutation": True}))
    finally:
        client.close()


if __name__ == "__main__":
    main()
