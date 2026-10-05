# Live one-bend connection validation — 2026-09-27

Scope: existing `add_schematic_connection` gets a guarded live branch. One
straight or L-shaped route between pins on distinct unnamed networks; not a
general polyline/batch/router API. Existing `add_wire` keeps its narrow behavior.

## Implementation and offline checks

- One CreateItems request, 1–2 new wires, disabled transport replay.
- Exact count/status/header checks, unordered geometry bijection and unique IDs,
  exact raw-object delta, unchanged metadata, complete two-network union.
- `connection-v1:` namespacing prevents collision with older tool receipts;
  coordinate integer/float spellings match, route choice remains significant.
- Terminal explicit partial refusals retain completion evidence and indexed
  statuses, remain blocked until explicit reviewed reconciliation. Malformed
  replies/timeouts remain unproven. No automatic retry/save/undo/ACK.
- Core topology/guards/receipt tests: 95 passed, 2 ignored.
- Wiring: 66 passed; components: 134 passed, 1 ignored.
- IPC reply parser: 3 passed; two-segment request/disconnect-no-resend: 2 passed.
- Hook: 20 passed; existing wiring harness: 3 passed.
- Connection harness endpoint pinning: 2 passed normally and with Python `-O`.
- Four-process persistent-context regression passed; debug build passed.

Independent review caught terminal partial-refusal replies losing dispatch
completion evidence. Implemented a separate connection reply decoder; the old
single-wire strict failure behavior is preserved. Added parser and execute/store
tests showing no success/retry claim, preserved original result, and recovery
only after explicit review. A test-only protobuf append incorrectly retained old
zero coordinates when reversing endpoints; fixed the fixture's full re-encoding,
not production geometry checks.

Harness review identified mismatch risk between a hardcoded raw precheck endpoint
and MCP-discovered endpoint. `--ipc-address` now pins both fresh MCP processes and
raw precheck, refusing a conflicting config; config/source hashes are protected.
Read-only dry-run does not claim execution freshness: `--execute` separately
checks no previous write receipts and an empty raw canvas. Existing null-ACK
session rows from dry-runs are preserved, not incorrectly treated as writes.

## Isolated real-editor setup

Previous `live-wire-compat-smoke` was explicitly read empty (including raw objects)
and normally closed without saving/deleting its history. Created a new blank
schematic through the existing community MCP and explicitly bound only its own
workspace. Original three-resistor hook binding was not changed.

- Workspace: `validation/live-connection-smoke`
- Design: `4692e8db-064a-423f-89c1-c83f56c148cd`
- Root UUID: `e6750783-cc3b-474a-965f-ef317fd4c251`
- Initial live snapshot: `a9b2c9dfd40424dc3dc05a37cb6205929df8cd01ce2df395765f527c8c4a004c`
- Editor PID at setup: 27712.

Read-only new-binary checks passed. Planned execution uses four new Device:R
symbols, two existing horizontal two-pin nets, and an L-shaped connection between
those nets. Any uncertain write stops the script; never rerun `--execute` to bypass
history. The script checks old databases and protected source/config files and
never saves, ACKs, undoes, rebinds an existing workspace, or changes global settings.

Execution command (ONLY on this unused test workspace before its first write):

```text
.venv-kicad/Scripts/python.exe validation/live_connection_smoke.py --workspace validation/live-connection-smoke --ipc-address ipc://C:/Tmp/kicad/api.sock --execute
```

## First real execution: intended union, native coalescing mismatch

After final pre-execution review found no remaining issues, executed exactly once.
Four placements and both existing horizontal wires returned applied_verified.
Connection operation `49a32d98-1df8-4148-8d88-7af80e366a6e` returned a validated
headerless reply, dispatch_completed=true, failed_items=[], but the exact raw
delta check returned needs_reconciliation. Execution stopped immediately and
its receipt remains blocked; no recovery or new-ID retry was performed.

Read-only native GetItems identified the mismatch:

- Old horizontal UUID `3cfb5d51-b48a-4a7e-b3f8-86a1be27682d` originally connected
  (76.2,72.39) to (101.6,72.39). KiCad extended its end to (127,72.39), retaining ID.
- The redundant newly returned horizontal segment was removed by native cleanup.
- New vertical UUID `ec72ca45-36e2-4c54-8b0e-8e8c674da403` connects
  (127,72.39) to (127,97.79).
- Other old horizontal UUID `be2f170d-3510-4e26-b3b8-6305195d6513` still connects
  (127,97.79) to (152.4,97.79).
- Four symbols remain; R1.1/R2.1/R3.1/R4.1 share one network and the four pin 2s
  remain isolated. There are five networks, as intended.
- After snapshot: `a71e939548fe5c95d2a29a9d06f1e3b020377ad3a28b876b740287c22a2cab9e`.
- Direct Codex context recheck observation 12 matched this snapshot; ACK null.

The script's finally checks confirmed protected saved sources/config and old test
database rows unchanged. Replay-success assertions were NOT reached; do not report
the whole smoke as passed. Editor remains open UNSAVED. Do not run --execute again
on this used workspace. The unchanged first-test unknown receipts remain protected.

## Offline coalescing compatibility correction

Added a narrowly scoped raw delta verifier. Exact equality remains the first
path. Otherwise only an expected end-to-end collinear group containing a new
segment may collapse wholly into one member UUID. Continuous nonoverlapping
coverage, same opaque non-ID/endpoint attributes, all unrelated raw objects and
groups, and full actual network union remain mandatory. No arbitrary segment
rewriting or UUID replacement is accepted. Unknown fields nested within UUID or
Vector2 are refused on normalization rather than dropped during comparison;
top-level unknown fields remain byte-compared.

`creation_reply_uuids` names the creation reply; `created_uuids` now only names
new IDs surviving native normalization. Tests cover valid native-style coalescing,
extent/UUID/style/unknown-field changes, nested unknown addition/removal/change,
unrelated object removal, and the existing refusal/concurrency/receipt boundaries.
The fixture models the observed geometry transformation; it is not a saved raw
pre-execution capture and cannot substitute for another positive live write.
No correction rewrites or unblocks the actual failed receipt. A new positive
coalescing-aware live execution still needs the user's review of current state
and subsequent guarded recovery/planning.

Final correction checks: 98 core tests passed, 2 ignored; debug build passed.
Independent follow-up review caught and closed the nested unknown-field comparison
gap; final delta review had no remaining findings, and the reviewer was closed.
Fresh corrected-binary read-only inspection confirmed the same live snapshot,
four components/five nets, and the unchanged blocked needs_reconciliation receipt;
database/source/hook hashes were unchanged by inspection. It did not retry the
write or reclassify the old operation. SpecAlign: 73 items, valid, zero unresolved
findings; new design/evidence stay proposed, no bulk acceptance performed.

## Explicit user review and guarded acceptance (2026-09-27)

The user supplied a screenshot of the four resistors and explicitly confirmed
the drawing was normal. Direct Codex context observation 13 returned the same
`a71e939548fe5c95d2a29a9d06f1e3b020377ad3a28b876b740287c22a2cab9e` snapshot:
all four pin 1s joined, four isolated pin 2s. Fresh write-status inspection
confirmed dispatch completion and recovery eligibility. Reconciliation with
receipt revision `473dcffdaa2f24dada6002ec3d407c846dde0b1b70b8e3765b40eca5c256fc29`
returned `reconciled_current_state`, `schematic_modified=false` and a durable
explicit-user-review audit. The original needs_reconciliation result remains;
only its block is released. No upper connection was resent, saved, undone or ACKed.

`live_connection_followup.py` is a separate, one-shot lower-pin test, not a
resume of the original smoke. It requires the fixed reviewed document/snapshot,
seven existing receipts and the matching explicit recovery audit. Its plan is
two lower horizontal pairs followed by a vertical-first route from R2.2 to R3.2,
staying clear of the upper network. Default mode is read-only. Four pure guard
tests pass normally and with Python -O. Read-only preflight on the corrected
binary confirms the same starting snapshot and blocked=false.

## Positive corrected-binary live execution and read-only completion

Executed the follow-up once. All three new operations returned applied_verified:

- R1.2–R2.2 straight: `223ee03f-12aa-4a30-bbcf-48772af8a8ee`.
- R3.2–R4.2 straight: `2e6b9f2b-b4c7-4299-ad12-a5006b164545`.
- R2.2–R3.2 vertical-first: `c78ffbe6-0494-437a-93bd-db025f890f4e`.

All intermediate full-network partition and unchanged metadata assertions passed.
The final test-only assertion incorrectly assumed coalescing must leave only one
new UUID, so the harness stopped before replay; it did NOT mark any write as
uncertain. Read-only native GetItems proved KiCad instead retained the NEW
horizontal UUID `b1c647fe-0a4d-434a-ba80-8f9b0dce667e`, extending it from
(101.6,105.41) to (152.4,105.41), and removed the previous lower-right horizontal
`2b5c3d58-7f16-466c-8a1d-e05f0fd0cfd2`. New vertical UUID
`f6e760f6-530e-4767-8efa-80f5a09d15ac` connects (101.6,80.01) to
(101.6,105.41). Both returned new IDs survive. The Rust group-member rule already
handled this case correctly; no production-code change was necessary.

Corrected the harness to verify exact native full-span geometry instead of the
old/new survivor count assumption. Did not rerun either creation harness.
Separate `live_connection_result_smoke.py` completed the checks on existing
successful operations, in normal and Python -O modes:

- Current snapshot `ab69b64b34f18e70e2d2f730625772610d3f74aac8c323a10e08f421bb6bcb4d`.
- Four symbols, six actual wire objects, exactly two networks: all four pin 1s
  joined, all four pin 2s joined. Native lower span confirms actual coalescing.
- A fresh MCP process repeats the final successful ID with integer x2=127;
  only historical receipt returned, live topology and native geometry unchanged.
- Old uncertain upper receipt/result and explicit user-review audit retained.
- All four database files (and existing sidecars), saved schematics, project
  configuration and hook hashes unchanged during completion checks; no ACK.
- Core topology/guard tests rerun: 98 passed, 2 ignored. Four follow-up precondition
  tests passed normally and with -O. First independent harness review had no
  blockers; final helper/result-check review is recorded separately below.

This establishes a positive live vertical-first connection and native coalescing
path on this exact KiCad build. It does not make the earlier horizontal-first
execution retrospectively successful, nor prove arbitrary routes/concurrency.
The editor remains open UNSAVED; do not close/restart before preserving anything
the user wishes to keep. New connection schema was exercised through fresh
project-MCP subprocesses, not the old long-lived Codex MCP connection.

Final independent review found two test-only issues: sidecar files needed
re-enumeration at the final integrity check, and unordered GetItems wire output
needed normalization before equality comparison. Both were fixed. Normal/-O
completion checks and -O guard tests passed again; static re-review had no new
findings and the reviewer was closed. Direct Codex context observation 20 matched
the final snapshot with four components/two four-pin nets and ACK still null.
Editor PID 27712 remained responding with the unsaved title. SpecAlign check:
73 items, valid, zero unresolved; only EVIDENCE-LIVE-CONNECTION-V1 body changed,
still proposed, no downstream impact or bulk acceptance.

## Codex restart: direct long-lived MCP verification (2026-09-27)

After the user restarted Codex and reported the editor closed, an explicit live
context read refused because no IPC endpoint was available. Main opened the same
bound `live-connection-smoke.kicad_sch`; the same MCP subsequently read it without
fallback/rebinding. Editor PID 39468 was responding, title without an unsaved star.
The saved drawing retained all four resistors and six wires, with two four-pin
networks. Context observation 21, ACK null, snapshot:
`7ee3eedbb9a1d56a7ed619daebf12117734478cd77a67edba2127b996021cc6d`.
Compared with the final historical after_view, only snapshot_id/source_fingerprint
differed; topology, metadata, pins, components and other view fields were equal.
Native exact six-wire geometry check also passed. No recreation was needed.

The live add_schematic_connection schema is now visible directly to Codex.
Direct replay of `c78ffbe6-0494-437a-93bd-db025f890f4e`, retaining its original
request strings and integer x2=127, returned applied_verified with
replayed_receipt=true and receipt_is_current_state=false. Changing x2 to 128
under the same ID refused before dispatch. Fresh status confirmed current view
and receipt unchanged; four databases/sidecar inventory, saved schematics and
project config/hook hashes stayed unchanged across direct replay/refusal calls.
This closes the connection schema/replay reload check, not a new-write test.

Initial replay used forward slashes in workspace/schematic rather than the
original Windows backslashes and was refused as different arguments. Restoring
the original strings succeeded. Paths are not canonicalized by numeric request
identity: preserve original argument spelling during replay. No identity rule,
historical result, ACK, binding or schematic was modified to bypass this refusal.
The hook remains bound to the original three-resistor drawing, not this test.
