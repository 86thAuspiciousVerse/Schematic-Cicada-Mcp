# Late IPC discovery fix

Date: 2026-09-27. No KiCad source edits, global settings, hook target changes or schematic writes.

## Diagnosis

The running MCP returned `no IPC endpoint` while Windows exposed the KiCad pipe
`C:\Tmp\kicad\api.sock`. A fresh MCP process could read the bound live test drawing.
Konnect resolves its configured address at startup; its core tools receive a
copy. Our live adapter rejected an empty address before constructing a client.
The upstream constructor itself only retries the process environment for an empty
address, not the default endpoint detector. Known-address reconnection and
discovery after an unresolved startup are different capabilities.

The test drawing really was empty: the saved file contains no symbols; the prior
placement experiment intentionally did not save R1. A successful historical
receipt is not proof that an object remains in a reopened document.

## Change

`sch_topology/live.rs` resolves an empty configured address at each live operation
boundary using process environment then upstream safe discovery. It preserves a
nonempty configured address and does not switch on connection failure.
`write.rs` checks existing receipts first, returning history even offline; only
new operations resolve once before receipt reservation, carrying the same address
through preflight, exactly one placement dispatch and readback. No retry,
automatic rebind, source-mode fallback, save or ACK is introduced.

Topology/context/recovery paths share the capture entry point. Other upstream
editor-navigation/PCB tools were inspected but not modified. Multi-window
discovery and migration away from a stale nonempty address remain out of scope.

## Verification

With workspace `PROTOC` configured:

```text
cargo test --manifest-path community/Konnect/Cargo.toml -p konnect-core sch_topology --locked --quiet
cargo build --manifest-path community/Konnect/Cargo.toml -p konnect --locked
.venv-kicad/Scripts/python.exe validation/late_ipc_mcp_smoke.py
.venv-kicad/Scripts/python.exe validation/recovery_mcp_smoke.py
.venv-kicad/Scripts/python.exe validation/context_mcp_smoke.py
.venv-kicad/Scripts/python.exe -m unittest discover -s validation -p test_project_hook.py
.venv-kicad/Scripts/python.exe -m unittest discover -s validation -p test_late_ipc.py
.venv-kicad/Scripts/python.exe -O -m unittest discover -s validation -p test_late_ipc.py
```

- Build passed. 69 core tests passed, 2 older opt-in integration tests ignored.
  Six new tests cover repeated discovery without caching failure, address
  precedence/no discovery for supplied addresses, pinning a resolved write address,
  actual Native adapter transport addresses across success/disconnection,
  offline success/pending/uncertain receipt replay, and no reservation on missing endpoint.
- In one real MCP process (final-build rerun PID 36292), a temporary default endpoint was absent at
  initialization and first read. A read-only NNG relay was then created, removed
  and recreated. Live reads succeeded on appearance and return; absence was
  refused without publishing an observation. The relay forwarded only an exact
  allowlist of five read commands to the real open `live-write-smoke` editor.
  **The actual editor was not restarted**; this specifically exercises endpoint
  availability changes without restarting MCP.
- With that editor reachable, requesting the original three-resistor file was
  refused as the wrong explicit target, rather than returning the open test file.
- Both saved file hashes, binding identity, session ACK and write receipts stayed
  unchanged. Successful reads appropriately advanced observations and binding.head.
  An initial test assertion incorrectly included that head in immutable identity;
  it was corrected before the passing run, without changing production behavior.
- Recovery read/refusal smoke passed with live status `inspected`; no real operation
  was accepted/unblocked. Four-process context regression and 20 hook tests passed.

The newly built executable is at the configured project path. The running old
MCP process was not killed; it requires one reload to adopt code changes. This is
different from requiring a reload after every subsequent KiCad launch.

The hook still targets the original `validation` binding, not the separate
`validation/live-write-smoke` binding. When only the latter is open, a hook
failure is expected target protection, not evidence that the fix failed.

## Review fixes

Independent review identified that resolving before checking historical receipts
would hide those receipts when offline. Discovery now runs only for new operations
inside the serialized duplicate check, before insertion; it performs no IPC.
The write adapter gained injectable transport verification for its three address
uses and single dispatch. The relay allowlist now uses an explicit exception, not
Python `assert`; two fake-upstream tests pass both normally and under `python -O`,
including zero forwarding for write/unknown commands. These changes do not enable
write retries or force-unlock uncertain operations.

Re-review found all three items resolved with no new blockers; both agents were
closed. Final-build relay, recovery, four-process context and hook regressions
were rerun successfully after the review fixes. Spec Align recorded the evidence
separately from the proposed design; final checks had no findings.
