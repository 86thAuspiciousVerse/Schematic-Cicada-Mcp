"""Manually invoke the real hook, NOT evidence of a desktop lifecycle event.

Requires exactly one open, already-bound schematic and CODEX_THREAD_ID.
Writes only MCP candidate/delivery state. Does not bind, acknowledge or edit.
"""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import time
from contextlib import closing

ROOT = Path(__file__).resolve().parent.parent


def main():
    session = os.environ["CODEX_THREAD_ID"]
    spec = importlib.util.spec_from_file_location("cicada_project_hook", ROOT / ".codex/hooks/schematic_context.py")
    hook = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(hook)
    source = hook.active_editor_path(ROOT)
    assert source is not None, "no unique project schematic editor"
    target = hook.bound_target(ROOT, source)
    assert target is not None, "editor schematic is not uniquely bound"
    workspace, design, _ = target
    db = workspace / ".konnect/cicada/sync.sqlite3"
    with closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)) as conn:
        def baseline():
            return conn.execute("SELECT ack_seq FROM sessions WHERE session_id=?", (session,)).fetchone()
        assert conn.execute("SELECT design_id FROM binding WHERE slot=1").fetchone()[0] == design
        before_hash = hashlib.sha256(source.read_bytes()).hexdigest()
        before_ack = baseline()
        before_count = conn.execute("SELECT count(*) FROM deliveries").fetchone()[0]
        start = time.monotonic()
        result = subprocess.run(
            [str(ROOT / ".venv-kicad/Scripts/python.exe"), "-B", str(ROOT / ".codex/hooks/schematic_context.py")],
            input=json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": str(ROOT),
                              "session_id": session, "prompt": "manual hook smoke"}).encode(),
            capture_output=True, timeout=12, cwd=ROOT,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        assert result.returncode == 0, result.stderr
        output = json.loads(result.stdout)
        context = output["hookSpecificOutput"]["additionalContext"]
        assert "get_schematic_context" in context and "未ACK" in context, output
        assert baseline() == before_ack, "hook consumed acknowledged baseline"
        assert hashlib.sha256(source.read_bytes()).hexdigest() == before_hash, "saved source changed"
        after_count = conn.execute("SELECT count(*) FROM deliveries").fetchone()[0]
        assert after_count == before_count + 1, "expected one candidate delivery"
        print(json.dumps({"invocation": "manual-subprocess-not-desktop-event", "seconds": round(time.monotonic()-start, 3),
                          "baseline_before_after": before_ack, "candidate_deliveries_added": 1,
                          "saved_source_unchanged": True, "hook_output": output}, ensure_ascii=True))


if __name__ == "__main__":
    main()
