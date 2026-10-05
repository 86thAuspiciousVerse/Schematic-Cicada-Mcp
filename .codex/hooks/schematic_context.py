"""Project-only UserPromptSubmit bridge. Never binds, acknowledges or writes a schematic.

The child MCP shares SQLite with Codex's MCP, not its stdio stream.
Only fixed instructions, validated IDs, booleans and counts enter hook context.
User prompt/transcript and schematic text are never forwarded or logged.
"""
import json
import ctypes
from contextlib import closing
from pathlib import Path
import queue
import re
import sqlite3
import subprocess
import sys
import threading
import time
import tomllib
import uuid

ROOT = Path(__file__).resolve().parents[2]
LIMIT = 2 * 1024 * 1024
SELECTION_SUMMARY_LIMIT = 8
CONTEXT_BYTE_LIMIT = 1100
FAILURE = (
    "[Cicada project sync] 本轮原理图自动同步不可用，状态未知；不代表编辑器已关闭或图为空。"
    "若本轮涉及原理图，请显式读取 get_schematic_context 后再回答或修改。"
    "不要自动切换 live/file、重绑或确认旧交付。其他任务正常继续。"
)
NO_EDITOR = "[Cicada project sync] 未能确定唯一的已打开原理图，自动同步未运行；不代表图为空。涉及原理图时请显式确认目标并读取 get_schematic_context。"
AMBIGUOUS = "[Cicada project sync] 检测到多个原理图编辑器，KiCad 当前接口不提供可靠的活动窗口身份；自动同步未运行。请显式确认目标，勿沿用其他图的基线。"
AMBIGUOUS_BINDING = "[Cicada project sync] 当前原理图匹配多个项目绑定，自动同步未运行；请显式确认设计身份，勿沿用旧基线。"
UNBOUND = "[Cicada project sync] 当前唯一原理图没有匹配的项目内显式绑定；自动同步未运行。请先确认文件并显式绑定，勿沿用旧图的基线。"


def windows_argv(command_line):
    """Use Windows' own quoting rules for a process command line."""
    argc = ctypes.c_int()
    fn = ctypes.windll.shell32.CommandLineToArgvW
    fn.argtypes = [ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_int)]
    fn.restype = ctypes.POINTER(ctypes.c_wchar_p)
    argv = fn(command_line, ctypes.byref(argc))
    if not argv:
        raise ValueError("invalid editor command line")
    try:
        return [argv[i] for i in range(argc.value)]
    finally:
        ctypes.windll.kernel32.LocalFree(ctypes.cast(argv, ctypes.c_void_p))


def active_editor_path(root):
    """One editor process with one explicit schematic argument; never infer focus/order."""
    if sys.platform != "win32":
        raise ValueError("Windows editor discovery only")
    script = ("@(Get-CimInstance Win32_Process -Filter \"name='eeschema.exe'\" | "
              "Select-Object ProcessId,CommandLine) | ConvertTo-Json -Compress")
    completed = subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
        cwd=root, capture_output=True, text=True, timeout=2,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    if completed.returncode != 0:
        raise ValueError("editor discovery unavailable")
    raw = json.loads(completed.stdout or "[]")
    records = [raw] if isinstance(raw, dict) else raw
    if not isinstance(records, list) or not all(isinstance(x, dict) for x in records):
        raise ValueError("invalid process inventory")
    if not records:
        return None
    if len(records) != 1:
        raise LookupError("multiple editors")
    line = records[0].get("CommandLine")
    if not isinstance(line, str) or not line:
        return None
    paths = [Path(x) for x in windows_argv(line)[1:]
             if x.lower().endswith(".kicad_sch")]
    if len(paths) != 1 or not paths[0].is_absolute():
        return None
    try:
        return contained(paths[0], root)
    except (OSError, ValueError):
        return None


def bound_target(root, editor):
    """Resolve an already-bound exact file by walking only its project ancestors."""
    matches = []
    for workspace in (editor.parent, *editor.parent.parents):
        if not workspace.is_relative_to(root):
            break
        db = workspace / ".konnect/cicada/sync.sqlite3"
        if not db.exists():
            continue
        if db.is_symlink() or not db.is_file() or contained(db, root) != db.resolve():
            raise ValueError("unsafe binding store")
        with closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True, timeout=0.2)) as conn:
            version = conn.execute("PRAGMA user_version").fetchone()[0]
            stored = conn.execute("SELECT workspace FROM meta").fetchone()
            binding = conn.execute(
                "SELECT design_id, schematic_uuid, path FROM binding WHERE slot=1"
            ).fetchone()
        if version != 1 or stored is None or not Path(stored[0]).samefile(workspace):
            raise ValueError("stale binding store")
        if binding is not None and Path(binding[2]).samefile(editor):
            matches.append((workspace, str(uuid.UUID(binding[0])), str(uuid.UUID(binding[1]))))
    if len(matches) > 1:
        raise LookupError("multiple bindings for editor")
    if not matches:
        return None
    return matches[0]


def output(context):
    return {"hookSpecificOutput": {"hookEventName": "UserPromptSubmit",
                                   "additionalContext": context}}


def contained(path, root):
    resolved = path.resolve(strict=True)
    if not resolved.is_relative_to(root):
        raise ValueError("outside project")
    return resolved


class Client:
    """Bounded newline JSON-RPC transport with a single total deadline."""
    def __init__(self, command, cwd, budget=7):
        self.deadline = time.monotonic() + budget
        self.messages = queue.Queue(maxsize=32)
        self.stopped = threading.Event()
        self.sequence = 0
        self.proc = subprocess.Popen(
            command, cwd=cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        self.reader = threading.Thread(target=self._drain, daemon=True)
        self.reader.start()

    def _put(self, message):
        while not self.stopped.is_set():
            try:
                self.messages.put(message, timeout=0.1)
                return
            except queue.Full:
                pass

    def _drain(self):
        try:
            while not self.stopped.is_set():
                line = self.proc.stdout.readline(LIMIT + 1)
                if not line or len(line) > LIMIT:
                    break
                self._put(json.loads(line))
        except (ValueError, OSError):
            pass
        finally:
            self._put(None)

    def send(self, packet):
        self.proc.stdin.write((json.dumps(packet) + "\n").encode("utf-8"))
        self.proc.stdin.flush()

    def call(self, method, params):
        self.sequence += 1
        self.send({"jsonrpc": "2.0", "id": self.sequence, "method": method, "params": params})
        while True:
            remaining = self.deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError("MCP deadline")
            response = self.messages.get(timeout=remaining)
            if not isinstance(response, dict):
                raise ValueError("invalid MCP response")
            if response.get("id") != self.sequence:
                continue
            if "error" in response:
                raise ValueError("MCP error")
            return response["result"]

    def close(self):
        self.stopped.set()
        # Terminate only the child we own; never the editor or Codex's MCP.
        if self.proc.poll() is None:
            self.proc.kill()
        self.proc.wait(timeout=1)
        self.reader.join(timeout=1)
        for stream in (self.proc.stdin, self.proc.stdout):
            stream.close()


def fetch(command, root, arguments):
    client = Client(command, root, budget=6)
    try:
        client.call("initialize", {
            "protocolVersion": "2024-11-05", "capabilities": {},
            "clientInfo": {"name": "cicada-project-hook", "version": "1"},
        })
        client.send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        result = client.call("tools/call", {"name": "get_schematic_context", "arguments": arguments})
        if result.get("isError"):
            raise ValueError("context unavailable")
        return json.loads(result["content"][0]["text"])
    finally:
        client.close()


def selection_summary(selection, snapshot):
    """Bounded identity-only data: never promote reference/value/label strings."""
    unknown = {"status": "unknown", "objects": None}
    if not isinstance(selection, dict):
        return unknown  # Older MCP process: lack of capability is not empty.
    status = selection.get("status")
    if status in ("unknown", "unavailable"):
        return {"status": status, "objects": None}
    if status not in ("present", "empty") or selection.get("snapshot_id") != snapshot:
        return unknown
    if selection.get("schema_version") == 2:
        try:
            count = selection["raw_object_count"]
            unmapped = selection["unmapped_object_count"]
            if (type(count) is not int or count < 0 or type(unmapped) is not int or not 0 <= unmapped <= count
                    or (status == "empty") != (count == 0)
                    or selection.get("expanded_for_explanation_only") is not True):
                return unknown
            components = selection["selected_component_ids"]
            nets = selection["selected_net_ids"]
            fingerprint = selection["selection_fingerprint"]
            if not isinstance(components, list) or not isinstance(nets, list):
                return unknown
            if any(not isinstance(x, str) for x in components + nets):
                return unknown
            components = [str(uuid.UUID(x)) for x in components]
            if (len(set(components)) != len(components) or len(set(nets)) != len(nets)
                    or len(components) > count or len(nets) > count
                    or any(not re.fullmatch(r"[0-9a-f]{64}", x) for x in nets)
                    or not isinstance(fingerprint, str) or not re.fullmatch(r"[0-9a-f]{64}", fingerprint)):
                return unknown
            return {"status": status, "raw_object_count": count, "component_count": len(components),
                    "selected_network_count": len(nets), "component_ids": components[:4], "network_ids": nets[:4],
                    "unmapped_object_count": unmapped, "selection_fingerprint": fingerprint,
                    "truncated": len(components) > 4 or len(nets) > 4,
                    "expanded_for_explanation_only": True}
        except (KeyError, ValueError, TypeError, AttributeError):
            return unknown
    objects = selection.get("objects")
    if not isinstance(objects, list) or (status == "empty") != (len(objects) == 0):
        return unknown
    kinds = {"schematic_symbol", "schematic_line", "schematic_label", "schematic_global_label",
             "schematic_hierarchical_label", "schematic_directive_label"}
    safe = []
    seen = set()
    for obj in objects:
        if not isinstance(obj, dict) or obj.get("object_type") not in kinds:
            return unknown
        try:
            identity = str(uuid.UUID(obj["kiid"]))
        except (ValueError, KeyError, TypeError, AttributeError):
            return unknown
        if identity in seen:
            return unknown
        seen.add(identity)
        if len(safe) < SELECTION_SUMMARY_LIMIT:
            safe.append({"kiid": identity, "object_type": obj["object_type"]})
    return {"status": status, "count": len(objects), "objects": safe,
            "truncated": len(objects) > SELECTION_SUMMARY_LIMIT}


def summarize(result, arguments, editor, expected_uuid):
    view = result["view"]
    if (view["complete"] is not True or result["baseline_advanced"] is not False
            or result["design_id"] != arguments["design_id"]
            or result["session_id"] != arguments["session_id"]
            or view["source_mode"] != arguments["source"]
            or str(uuid.UUID(view["schematic_uuid"])) != expected_uuid
            or not Path(view["path"]).samefile(editor)):
        raise ValueError("untrusted envelope")
    status = result["status"]
    if status not in ("initial_baseline", "compared"):
        raise ValueError("unknown status")
    delta = result["diff"]
    changes = {"topology_changed": None, "metadata_changed": None}
    if status == "compared":
        for key in changes:
            if type(delta[key]) is not bool:
                raise ValueError("invalid delta")
            changes[key] = delta[key]
    elif delta is not None:
        raise ValueError("invalid initial baseline")
    sequence = result["observation_sequence"]
    if type(sequence) is not int or sequence < 1:
        raise ValueError("invalid sequence")
    snapshot = view["snapshot_id"]
    if not isinstance(snapshot, str) or not re.fullmatch(r"[0-9a-f]{64}", snapshot):
        raise ValueError("invalid snapshot")
    summary = {"status": status, "observation_sequence": sequence, "snapshot_id": snapshot,
               "design_id": arguments["design_id"], "schematic_uuid": expected_uuid, **changes,
               "components": len(view["components"]), "nets": len(view["nets"]),
               "selection": selection_summary(result.get("selection"), snapshot)}
    annotations = result.get("annotations")
    if annotations is not None:
        if not isinstance(annotations, dict) or annotations.get("schema_version") != 1:
            raise ValueError("invalid annotation envelope")
        counts = {}
        for key in ("total", "review_count", "dormant_count", "selected_count"):
            value = annotations.get(key)
            if type(value) is not int or not 0 <= value <= 2000:
                raise ValueError("invalid annotation count")
            counts[key] = value
        difference = result.get("annotation_diff")
        if not isinstance(difference, dict) or type(difference.get("baseline_known")) is not bool:
            raise ValueError("invalid annotation delta")
        changed = difference.get("changed")
        if (difference["baseline_known"] and type(changed) is not bool
                or not difference["baseline_known"] and changed is not None):
            raise ValueError("invalid annotation change")
        summary["annotations"] = {**counts, "changed": changed}
    # Put the non-truncatable action first. Never include diagram text or delivery tokens.
    prefix = ("[Cicada] 未ACK，差异非历史。涉图按参数回读 get_schematic_context，"
              "核对view/selection/annotations后仅ACK回读delivery_id。"
              "unknown非空；扩网不授权写入。\n参数:")
    def render():
        return prefix + json.dumps(arguments, ensure_ascii=True) + "\n摘要:" + json.dumps(summary, ensure_ascii=True)
    context = render()
    if len(context.encode("utf-8")) > CONTEXT_BYTE_LIMIT:
        summary["selection"].pop("component_ids", None)
        summary["selection"].pop("network_ids", None)
        summary["selection"]["truncated"] = True
        context = render()
    if len(context.encode("utf-8")) > CONTEXT_BYTE_LIMIT:
        # Identity was verified above and design_id already lives in parameters.
        # Remove duplicate provenance, not the new annotation change signal.
        summary.pop("design_id", None)
        summary.pop("schematic_uuid", None)
        summary.pop("snapshot_id", None)
        summary["selection"].pop("selection_fingerprint", None)
        context = render()
    return output(context if len(context.encode("utf-8")) <= CONTEXT_BYTE_LIMIT else FAILURE)


def handle(event, root=ROOT, fetcher=fetch, discoverer=active_editor_path):
    if not isinstance(event, dict) or event.get("hook_event_name") != "UserPromptSubmit":
        return None
    root = root.resolve(strict=True)
    try:
        cwd = Path(event["cwd"])
        if not cwd.is_absolute() or not cwd.resolve(strict=True).is_relative_to(root):
            return None
    except (KeyError, TypeError, OSError, ValueError):
        return None
    try:
        settings = json.loads((root / ".codex/cicada-sync.json").read_text(encoding="utf-8"))
        if settings.get("enabled") is not True:
            return None
        config = tomllib.loads((root / ".codex/config.toml").read_text(encoding="utf-8"))
        server = config["mcp_servers"]["konnect_schematic_dev"]
        if server.get("enabled", True) is not True:
            return None
        allowed = server.get("enabled_tools")
        if ("get_schematic_context" in server.get("disabled_tools", [])
                or (allowed is not None and "get_schematic_context" not in allowed)):
            # Respect explicit tool policy; do not instruct the model to bypass it.
            return None
        session = event["session_id"]
        if not isinstance(session, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,200}", session):
            raise ValueError("invalid session")
        if settings.get("target") != "active_bound_editor":
            raise ValueError("unsupported target policy")
        source = settings["source"]
        if source != "live":
            # File capture spawns kicad-cli; process-tree cleanup needs a separate
            # Windows lifecycle implementation before enabling it in this hook.
            return output("[Cicada project sync] 此版自动 hook 仅支持 live；当前配置模式未同步。"
                          "不要从旧基线推断现状，也不要自动换模式或重绑。其他任务正常继续。")
        # Fixed executable/config allowlist; do not run arbitrary configured shell commands.
        executable = contained(Path(server["command"]), root)
        expected_config = contained(root / ".codex/konnect.toml", root)
        relative_executable = executable.relative_to(root).as_posix()
        if not re.fullmatch(r"tooling/konnect-build-v[0-9]+/debug/konnect\.exe", relative_executable):
            raise ValueError("unexpected server executable")
        args = server["args"]
        if len(args) != 2 or args[0] != "--config" or Path(args[1]).resolve(strict=True) != expected_config:
            raise ValueError("unexpected server arguments")
        if Path(server["cwd"]).resolve(strict=True) != root:
            raise ValueError("unexpected server cwd")
        try:
            editor = discoverer(root)
        except LookupError:
            return output(AMBIGUOUS)
        if editor is None:
            return output(NO_EDITOR)
        editor = contained(Path(editor), root)
        try:
            target = bound_target(root, editor)
        except LookupError:
            return output(AMBIGUOUS_BINDING)
        if target is None:
            return output(UNBOUND)
        workspace, design, expected_uuid = target
        arguments = {"workspace": workspace.as_posix(), "design_id": design,
                     "session_id": session, "source": source}
        result = fetcher([str(executable), "--config", str(expected_config)], root, arguments)
        return summarize(result, arguments, editor, expected_uuid)
    except Exception:
        # No error text/prompt/diagram text is promoted to developer instructions.
        return output(FAILURE)


def main():
    try:
        raw = sys.stdin.buffer.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise ValueError("oversized input")
        result = handle(json.loads(raw))
    except Exception:
        result = output(FAILURE)
    if result:
        sys.stdout.buffer.write((json.dumps(result, ensure_ascii=True) + "\n").encode("utf-8"))
    # Always exit zero: a sync failure must not block normal Codex work.


if __name__ == "__main__":
    main()
