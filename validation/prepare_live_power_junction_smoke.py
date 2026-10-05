"""Create a disposable, explicitly bound single-sheet live-write test drawing.

Refuses any pre-existing target. All setup edits are file-mode before opening
KiCad; later live tests must not save this file or touch another drawing.
"""
import json
import os
from pathlib import Path

from context_mcp_smoke import start


def main():
    root = Path(__file__).resolve().parent.parent
    workspace = root / "validation/live-power-junction-smoke"
    schematic = workspace / "live-power-junction-smoke.kicad_sch"
    if workspace.exists():
        raise RuntimeError(f"refusing existing test workspace: {workspace}")
    symbol_dir = Path("C:/Program Files/KiCad/10.99/share/kicad/symbols")
    if not (symbol_dir / "Device.kicad_sym").is_file():
        raise RuntimeError("installed Device symbol library not found")
    workspace.mkdir()
    client = start(root, env=dict(os.environ, KICAD10_SYMBOL_DIR=str(symbol_dir)))
    try:
        client.tool("create_schematic", {"path": str(schematic)})
        for reference, x, y in (
            ("C1", 80.01, 80.01), ("C2", 120.65, 80.01),
            ("C3", 100.33, 60.96), ("C4", 100.33, 99.06),
            ("C5", 160.02, 80.01), ("C6", 180.34, 80.01),
        ):
            client.tool("add_schematic_component", {
                "schematic": str(schematic), "lib_id": "Device:C",
                "reference": reference, "x": x, "y": y,
            })
        for first, pin1, second, pin2 in (("C1", "1", "C2", "1"),
                                           ("C3", "2", "C4", "1")):
            client.tool("connect_pins", {
                "schematic": str(schematic), "ref1": first, "pin1": pin1,
                "ref2": second, "pin2": pin2,
            })
        topology = client.tool("get_schematic_topology", {
            "schematic": str(schematic), "source": "file",
        })
        view = topology.get("view", topology)
        if not view.get("complete") or len(view.get("components", [])) != 6:
            raise RuntimeError("test drawing did not form a complete six-capacitor graph")
        bound = client.tool("bind_schematic_context", {
            "workspace": str(workspace), "schematic": str(schematic), "source": "file",
        })
        print(json.dumps({"workspace": str(workspace), "schematic": str(schematic),
                          "binding": bound, "nets": view["nets"]}, ensure_ascii=False))
    finally:
        client.close()


if __name__ == "__main__":
    main()
