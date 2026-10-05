"""Same MCP process: missing -> late endpoint -> lost -> returned endpoint.

Requires the bound live-write-smoke drawing open. A disposable read-only NNG
relay appears AFTER MCP initialization; no editor restart or writes are needed.
Only the MCP child's TMP/TEMP changes. Global settings and project bindings do not.
"""
import json
import os
import sqlite3
import sys
import tempfile
import threading
from pathlib import Path

import pynng
from topology_mcp_smoke import Client, digest

sys.path.insert(0, str(Path(__file__).parent / "generated"))
from common import envelope_pb2

ALLOWED = {
    "kiapi.common.commands.GetOpenDocuments",
    "kiapi.common.commands.GetSelection",
    "kiapi.common.commands.GetItems",
    "kiapi.schematic.commands.GetSchematicHierarchy",
    "kiapi.schematic.commands.GetSchematicNetlist",
}


def require_read_only(packet):
    request = envelope_pb2.ApiRequest.FromString(packet)
    command = request.message.type_url.rsplit("/", 1)[-1]
    if command not in ALLOWED:
        raise ValueError(f"refusing non-read-only command: {command}")
    return command


def forward_read_only(packet, forward):
    command = require_read_only(packet)
    return command, forward(packet)


class ReadOnlyRelay:
    def __init__(self, address, upstream):
        self.socket = pynng.Rep0(listen=address, recv_timeout=100, send_timeout=2000)
        self.stop = threading.Event()
        self.errors = []
        self.commands = []
        self.upstream = upstream
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()

    def run(self):
        try:
            while not self.stop.is_set():
                try:
                    packet = self.socket.recv()
                except pynng.Timeout:
                    continue
                command, reply = forward_read_only(packet, self.exchange)
                self.commands.append(command)
                self.socket.send(reply)
        except Exception as error:
            self.errors.append(str(error))

    def exchange(self, packet):
        with pynng.Req0(dial=self.upstream, send_timeout=3000, recv_timeout=3000) as peer:
            peer.send(packet)
            return peer.recv()

    def close(self):
        self.stop.set()
        self.thread.join(timeout=8)
        self.socket.close()
        assert not self.thread.is_alive(), "relay thread did not stop"
        assert not self.errors, self.errors


def main():
    root = Path(__file__).resolve().parent.parent
    workspace = root / "validation/live-write-smoke"
    source = workspace / "live-write-smoke.kicad_sch"
    original = root / "validation/ipc-smoke.kicad_sch"
    hashes = (digest(source), digest(original))
    with sqlite3.connect((workspace / ".konnect/cicada/sync.sqlite3").as_uri() + "?mode=ro", uri=True) as db:
        design = db.execute("SELECT design_id FROM binding").fetchone()[0]
        def preserved():
            # binding.head intentionally advances on a successful observation;
            # the identity columns and session ACK must not change.
            return (db.execute("SELECT slot,design_id,schematic_uuid,path FROM binding").fetchall(),
                    db.execute("SELECT * FROM sessions ORDER BY session_id").fetchall(),
                    db.execute("SELECT * FROM live_write_receipts ORDER BY operation_id").fetchall())
        before = preserved()
        with tempfile.TemporaryDirectory(prefix="cicada-late-ipc-") as tmp:
            environment = os.environ.copy()
            environment.pop("KICAD_API_SOCKET", None)
            environment.update(TMP=tmp, TEMP=tmp)
            endpoint = "ipc://" + str(Path(tmp) / "kicad/api.sock")
            client = Client(root, env=environment)
            relay = None
            try:
                client.call("initialize", {"protocolVersion":"2024-11-05", "capabilities":{},
                            "clientInfo":{"name":"late-ipc-readonly-smoke", "version":"1"}})
                pid = client.proc.pid
                args = {"workspace":str(workspace), "design_id":design,
                        "session_id":"01a0b431-dbe8-7a32-acfa-d2940e11fa2a", "source":"live"}
                first = client.tool("get_schematic_context", args, expect_error=True)
                assert "endpoint unavailable" in first["content"][0]["text"], first
                assert preserved() == before
                relay = ReadOnlyRelay(endpoint, "ipc://C:/Tmp/kicad/api.sock")
                current = client.tool("get_schematic_context", args)
                assert current["view"]["complete"] and current["view"]["source_mode"] == "live"
                assert current["view"]["schematic_uuid"] == "adb75017-e05d-46a5-a1b2-88c2a6b44fb8"
                # A reachable editor is not permission to switch document.
                wrong = client.tool("get_schematic_topology", {
                    "schematic":str(original), "source":"live"}, expect_error=True)
                assert "not the explicit root schematic target" in wrong["content"][0]["text"], wrong
                count = db.execute("SELECT COUNT(*) FROM observations").fetchone()[0]
                relay.close()
                relay = None
                lost = client.tool("get_schematic_context", args, expect_error=True)
                assert "endpoint unavailable" in lost["content"][0]["text"], lost
                assert db.execute("SELECT COUNT(*) FROM observations").fetchone()[0] == count
                relay = ReadOnlyRelay(endpoint, "ipc://C:/Tmp/kicad/api.sock")
                returned = client.tool("get_schematic_context", args)
                assert returned["view"]["snapshot_id"] == current["view"]["snapshot_id"]
                assert client.proc.pid == pid and client.proc.poll() is None
                assert preserved() == before
                assert (digest(source), digest(original)) == hashes
                print(json.dumps({"result":"passed", "same_mcp_pid":pid,
                    "late_endpoint_and_return":"live read succeeded", "lost_endpoint":"refused without observation",
                    "wrong_document":"refused", "components":len(current["view"]["components"]),
                    "source_binding_receipts_ack":"unchanged", "editor_mutations":0,
                    "method":"temporary read-only NNG relay; real editor was not restarted"}))
            finally:
                client.close()
                if relay:
                    relay.close()


if __name__ == "__main__":
    main()
