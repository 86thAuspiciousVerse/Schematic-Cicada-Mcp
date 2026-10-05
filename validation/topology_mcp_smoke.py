"""Read-only stdio MCP smoke. Writes only disposable copies in a temp directory.

Run with the workspace Python. Use --live with an already open disposable
schematic to test unsaved state; this script never opens, saves or edits KiCad.
"""
import argparse
import hashlib
import json
import queue
import shutil
import subprocess
import tempfile
import threading
import tomllib
from pathlib import Path


class Client:
    def __init__(self, root, *, env=None, binary=None):
        self.proc = subprocess.Popen(
            [str(binary or root / "community/Konnect/target/debug/konnect.exe"),
             "--config", str(root / ".codex/konnect.toml")],
            cwd=root, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, text=True, encoding="utf-8", env=env,
        )
        self.messages = queue.Queue()
        self.sequence = 0
        def drain():
            try:
                for line in self.proc.stdout:
                    self.messages.put(json.loads(line))
            finally:
                self.messages.put(None)
        self.reader = threading.Thread(target=drain, daemon=True)
        self.reader.start()

    def call(self, method, params):
        self.sequence += 1
        packet = {"jsonrpc": "2.0", "id": self.sequence, "method": method, "params": params}
        self.proc.stdin.write(json.dumps(packet) + "\n")
        self.proc.stdin.flush()
        while True:
            response = self.messages.get(timeout=60)
            if response is None:
                raise RuntimeError("MCP exited before replying")
            if response.get("id") != self.sequence:
                continue
            if "error" in response:
                raise RuntimeError(response["error"])
            return response["result"]

    def tool(self, name, arguments, expect_error=False):
        result = self.call("tools/call", {"name": name, "arguments": arguments})
        assert bool(result.get("isError")) == expect_error, result
        if expect_error:
            return result
        return json.loads(result["content"][0]["text"])

    def close(self):
        if self.proc.poll() is None:
            self.proc.stdin.close()
            try:
                self.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.proc.terminate()
                self.proc.wait(timeout=5)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    client = Client(root)
    try:
        initialized = client.call("initialize", {
            "protocolVersion": "2024-11-05", "capabilities": {},
            "clientInfo": {"name": "cicada-topology-smoke", "version": "1"},
        })
        initial_tools = client.call("tools/list", {})["tools"]
        names = {tool["name"] for tool in initial_tools}
        assert {"get_schematic_topology", "compare_schematic_topology"} <= names
        for tool in initial_tools:
            assert tool["inputSchema"]["type"] == "object", tool["name"]
        active = client.tool("get_active_toolsets", {})
        assert {item["name"] for item in active["active_toolsets"]} == {
            "project", "config", "editor_navigation", "sch_components",
            "sch_wiring", "sch_analysis", "sch_export", "library", "datasheet",
        }, active
        assert "place_component" not in names  # PCB placement stays unloaded.
        config = tomllib.loads((root / ".codex/config.toml").read_text(encoding="utf-8"))
        assert config["mcp_optional_startup_grace_ms"] == 0
        disabled = set(config["mcp_servers"]["konnect_schematic_dev"]["disabled_tools"])
        assert disabled <= names, disabled - names  # Catch stale filter entries.
        visible = names - disabled
        assert {"get_schematic_topology", "compare_schematic_topology", "search_symbols"} <= visible
        assert not {"load_toolset", "unload_toolset", "update_pcb_from_schematic",
                    "open_project", "save_project", "resolve_cross_probe_target"} & visible
        assert not any("footprint" in name for name in visible)
        print(json.dumps({"initial_tool_count": len(names), "configured_visible_count": len(visible),
                          "explicit_load_calls": 0, "client_filter": "config checked; not a Codex reconnect"}))
        with tempfile.TemporaryDirectory(prefix="cicada-ir-") as tmp:
            fixture = root / "community/Konnect/crates/konnect-core/tests/fixtures/no_connect_carry_kicad10.kicad_sch"
            target = Path(tmp) / fixture.name
            shutil.copyfile(fixture, target)
            before = digest(target)
            view = client.tool("get_schematic_topology", {"schematic": str(target), "source": "file"})
            assert view["complete"], view["limitations"]
            assert len(view["components"]) == 4
            assert digest(target) == before
            same = client.tool("compare_schematic_topology", {
                "before_snapshot_id": view["snapshot_id"], "after_snapshot_id": view["snapshot_id"],
            })
            assert not same["topology_changed"] and not same["metadata_changed"]
            client.tool("compare_schematic_topology", {
                "before_snapshot_id": "expired", "after_snapshot_id": view["snapshot_id"],
            }, expect_error=True)
            print(json.dumps({"server": initialized["serverInfo"], "file": {
                "components": len(view["components"]), "pins": len(view["pins"]),
                "nets": len(view["nets"]), "unchanged_source": True, "same_snapshot_diff": "passed",
            }}, ensure_ascii=False))
        if args.live:
            target = args.live.resolve()
            before = digest(target)
            view = client.tool("get_schematic_topology", {"schematic": str(target), "source": "live"})
            assert view["complete"], view["limitations"]
            assert digest(target) == before
            client.tool("get_schematic_topology", {"schematic": str(target), "source": "file"}, expect_error=True)
            print(json.dumps({"live": {"components": len(view["components"]), "pins": len(view["pins"]),
                "nets": len(view["nets"]), "unchanged_saved_source": True,
                "file_mode_while_locked": "refused", "topology_revision": view["topology_revision"]}}, ensure_ascii=False))
    finally:
        client.close()


if __name__ == "__main__":
    main()
