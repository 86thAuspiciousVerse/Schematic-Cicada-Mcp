# Limited live-write recovery verification

Date: 2026-09-26. Environment: Windows, Rust 1.96.0, Protobuf 36.2, local Konnect fork. This is a follow-up to [live placement](LIVE-PLACEMENT-RESULTS.md), not validation of live wiring or general recovery.

## Implemented boundary

- `get_schematic_write_status` reads one bound historical receipt and attempts a fresh live observation. Missing editor/IPC returns `live_state_unavailable`, not a saved-file substitution or an empty schematic. It does not advance the delivered/acknowledged baseline.
- `reconcile_schematic_operation` requires explicit user review, a reason, the inspected receipt revision and the fresh snapshot. It rechecks both, then atomically records acceptance of current state and unblocks that receipt. The original result remains intact; this is not proof that the original action succeeded.
- Only blocked `needs_reconciliation` / `outcome_unknown` receipts carrying explicit `dispatch_completed: true` qualify. Pending/crashed writers, transport-uncertain dispatch and legacy receipts without that evidence remain blocked. No force-unlock path is supplied.
- Acceptance never edits/saves/undoes the schematic, retries the original action or acknowledges context. Reusing the old operation ID returns its historical resolution without dispatch. Subsequent operations must freshly read and plan against current state.
- SQLite serialization protects local receipt/audit transitions, not the KiCad editor. A human can still edit after the read; future writes retain their preflight/readback checks. The user-review flag expresses a workflow assertion, not an independently authenticated approval.

## Automated verification

Commands run from the repository root, with `PROTOC` pointing at `tooling/protoc-36.2/bin/protoc.exe`:

```text
cargo test --manifest-path community/Konnect/Cargo.toml -p konnect-core sch_topology --locked --quiet
cargo build --manifest-path community/Konnect/Cargo.toml -p konnect --locked
.venv-kicad/Scripts/python.exe validation/recovery_mcp_smoke.py
.venv-kicad/Scripts/python.exe validation/context_mcp_smoke.py
.venv-kicad/Scripts/python.exe -m unittest discover -s validation -p test_project_hook.py
```

Core suite: 63 passed, 2 existing live/CLI tests ignored. Five new store tests cover pending/legacy/unproven completion refusals, user-reviewed acceptance, preserved history and no replay, stale receipt/snapshot/identity/mode/approval refusals, competing accepts (exactly one succeeds), and refusal to reopen successful/refused receipts. Existing write tests additionally verify completion flags for transport failure, valid reply with failed readback, and valid reply with failed verification. File-mode rejection uses a recomputed valid snapshot, rather than accidentally testing only a corrupt hash.

Build succeeded. Twenty hook tests passed. Four independent stdio MCP processes passed the existing disposable-file context regression (restart persistence, unacknowledged differences, session isolation and idempotent acknowledgement).

The recovery smoke starts the real newly built MCP process, confirms both tools are registered, and reads historical successful operation `cd61323b-c69c-4b90-9e21-8213dbd2170f` in `validation/live-write-smoke`. It returned `live_state_unavailable` with `current_view: null`: no usable editor IPC endpoint was present. An acceptance request without explicit review was refused. Saved schematic hash, receipt rows, session/ACK rows and observation count stayed unchanged. This is a real MCP read/refusal test, **not** a positive live recovery test.

Positive acceptance and concurrency were tested only on disposable synthetic stores. No actual operation was accepted/unblocked in the user's project. The original three-resistor drawing and `.codex/cicada-sync.json` binding were not changed. New recovery tools were verified in a separate subprocess; availability in the already-running Codex MCP connection still requires reloading it.

## Independent review and remaining work

Independent review identified an unsafe legacy-status fallback: old `needs_reconciliation` alone did not prove a remote dispatch had stopped. The fallback was removed; explicit completion evidence is now mandatory. Two test gaps (file-mode snapshot integrity and completion-flag assertions) were fixed. Re-review reported no remaining findings in scope; the reviewer did not run the tests.

Still unverified: positive recovery against an actual open editor after a valid response/readback discrepancy, broader real human/AI interleavings, and safe recovery from pending/crash/transport-unknown operations. Do not delete the database or change operation IDs to bypass these blocks. Live wiring and the decision/datasheet workflow remain separate next slices.
