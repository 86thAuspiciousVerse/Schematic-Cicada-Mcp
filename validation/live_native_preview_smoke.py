"""Read-only native preview smoke. Never opens/restores/saves/edits the editor.

The user must already have a disposable, bound single-sheet/default-variant
schematic open. --require-minimized checks Windows state but never captures pixels.
"""
import argparse
import base64
import ctypes
import hashlib
import json
import os
from pathlib import Path
from context_mcp_smoke import start


def minimized_state():
    if os.name != "nt":
        return None
    user32 = ctypes.windll.user32
    user32.GetWindowTextLengthW.argtypes = [ctypes.c_void_p]
    user32.GetWindowTextW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int]
    user32.IsIconic.argtypes = [ctypes.c_void_p]
    callback_type = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    states = []
    @callback_type
    def callback(hwnd, _):
        title = ctypes.create_unicode_buffer(user32.GetWindowTextLengthW(hwnd) + 1)
        user32.GetWindowTextW(hwnd, title, len(title))
        if "live-common-edit-smoke" in title.value and "原理图" in title.value:
            states.append(bool(user32.IsIconic(hwnd)))
        return True
    user32.EnumWindows(callback, 0)
    assert len(states) == 1, states
    return states[0]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--require-minimized", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    schematic = root / "validation/live-common-edit-smoke/live-common-edit-smoke.kicad_sch"
    disk_before = hashlib.sha256(schematic.read_bytes()).hexdigest()
    minimized_before = minimized_state()
    if args.require_minimized:
        assert minimized_before is True
    client = start(root, env=dict(os.environ, KICAD_API_SOCKET="ipc://C:/Tmp/kicad/api.sock"))
    try:
        observed = client.tool("cicada_observe_live", {})
        token = observed["context_token"]
        result = client.call("tools/call", {"name": "cicada_preview_schematic", "arguments": {"context_token": token}})
        assert not result.get("isError"), result
        metadata = json.loads(result["content"][0]["text"])
        images = [item for item in result["content"] if item["type"] == "image"]
        assert len(images) == 1 and images[0]["mimeType"] == "image/png"
        image = base64.b64decode(images[0]["data"], validate=True)
        assert image.startswith(b"\x89PNG\r\n\x1a\n")
        after = client.tool("cicada_observe_live", {})
        assert after["view"]["snapshot_id"] == observed["view"]["snapshot_id"] == metadata["snapshot_id"]
        assert after["selection"]["selection_fingerprint"] == observed["selection"]["selection_fingerprint"]
        disk_after = hashlib.sha256(schematic.read_bytes()).hexdigest()
        assert disk_before == disk_after
        minimized_after = minimized_state()
        assert minimized_after == minimized_before
        refused = client.tool("cicada_preview_schematic", {"context_token": "not-an-observation"}, expect_error=True)
        output = root / "validation/LIVE-NATIVE-PREVIEW.png"
        output.write_bytes(image)
        evidence = dict(metadata, disk_hash=disk_after, minimized_before=minimized_before,
                        minimized_after=minimized_after, image_sha256=hashlib.sha256(image).hexdigest(),
                        live_components=[c["reference"] for c in observed["view"]["components"]],
                        unknown_token_refused=refused["isError"], selection_preserved=True,
                        snapshot_preserved=True, disk_preserved=True)
        (root / "validation/LIVE-NATIVE-PREVIEW-RESULT.json").write_text(json.dumps(evidence, indent=2), encoding="utf-8")
        print(json.dumps(evidence))
    finally:
        client.close()


if __name__ == "__main__":
    main()
