"""Create one isolated two-capacitor file-mode fixture for live global-label tests.

Setup is explicit and refuses an existing workspace. No live editor is touched.
"""
import json
import os
from pathlib import Path

from context_mcp_smoke import start


def main():
    root = Path(__file__).resolve().parent.parent
    workspace = root / "validation/live-global-label-smoke"
    schematic = workspace / "live-global-label-smoke.kicad_sch"
    symbol_dir = Path("C:/Program Files/KiCad/10.99/share/kicad/symbols")
    if not (symbol_dir / "Device.kicad_sym").is_file():
        raise RuntimeError("installed Device symbol library not found")
    resume_empty = workspace.exists()
    if resume_empty:
        if not schematic.is_file() or set(workspace.iterdir()) != {schematic}:
            raise RuntimeError(f"refusing nonempty or unexpected existing workspace: {workspace}")
    else:
        workspace.mkdir()
    client = start(root, env=dict(os.environ, KICAD10_SYMBOL_DIR=str(symbol_dir)))
    try:
        names = {tool["name"] for tool in client.call("tools/list", {})["tools"]}
        required = {"create_schematic", "add_schematic_component", "bind_schematic_context",
                    "cicada_add_global_label"}
        if not required <= names:
            raise RuntimeError(f"required tools unavailable: {required - names}")
        if resume_empty:
            observed = client.tool("get_schematic_topology", {
                "schematic": str(schematic), "source": "file",
            })
            view = observed.get("view", observed)
            if not view.get("complete") or view.get("components") != []:
                raise RuntimeError("existing setup drawing is not a complete blank schematic")
        else:
            client.tool("create_schematic", {"path": str(schematic)})
        for reference, x in (("C1", 100.0), ("C2", 140.0)):
            client.tool("add_schematic_component", {
                "schematic": str(schematic), "lib_id": "Device:C",
                "reference": reference, "x": x, "y": 80.0,
            })
        bound = client.tool("bind_schematic_context", {
            "workspace": str(workspace), "schematic": str(schematic), "source": "file",
        })
        print(json.dumps({"workspace": str(workspace), "schematic": str(schematic),
                          "binding": bound}, ensure_ascii=False))
    finally:
        client.close()


if __name__ == "__main__":
    main()
