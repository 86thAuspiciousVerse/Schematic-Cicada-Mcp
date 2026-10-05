# First live wire slice — 2026-09-27

## Status

The restricted single live-wire slice now has a positive real-editor result.
After user-reviewed recovery of the second test's existing upper wire, a NEW
lower-wire intent passed exact object/geometry and topology verification with the
corrected coordinate mapping. Cross-process replay of that successful operation
returned history without changing the live snapshot. Historical failures remain
historical; the first completion-unproven receipt remains blocked. General routing
and arbitrary concurrency are not covered by this acceptance.

## Real run and preserved state

- KiCad `10.99.0-4187-g11152c1ff1`, native editor, no source modification.
- Workspace: `validation/live-write-smoke`; original three-resistor drawing untouched.
- Design: `d9158a7d-ea16-479f-a8b2-85167d74db36`.
- Root UUID: `adb75017-e05d-46a5-a1b2-88c2a6b44fb8`.
- R1 placement `762dd523-5342-47c3-8120-88f116a6d5c4`: applied_verified.
- R2 placement `652be5d3-b91f-47b6-8eb3-c99eff235151`: applied_verified.
- Stale-snapshot live wire and file-mode write while editor open: refused.
- Wire operation `a07007e4-3727-43fb-b8c8-40a352b788ba`: outcome_unknown,
  dispatch_completed=false, requires_reconciliation=true.
- Old parser error: `wire response target absent/mismatched; outcome uncertain`.
- Readback: two components, three nets; R1.1 and R2.1 share one net, both pin 2s
  remain separate. This proves observed connectivity, not a fully validated reply.
- Snapshot: `73ee4bff36c8b4a3b3376e67d54b576bc7af0634aed0271fde9124d75ab48a5e`.
- Subsequent explicit live read (observation 22) returned the same snapshot.
- Source files were not saved; no undo, retry, ACK, database edit, rebind or unlock.
  Project hook still targets the original three-resistor design.

The script stopped at the unsuccessful wire receipt; its later cross-process
wire replay and final ACK/binding assertions were not reached. Do not rerun
`live_wiring_smoke.py --execute` against this nonempty blocked drawing.

## Compatibility evidence and fix

[Exact installed KiCad source](https://github.com/KiCad/kicad-source-mirror/blob/11152c1ff14d30d7dd6ea690e339c7ea9f0e8f5b/common/api/api_handler_editor.cpp)
shows `API_HANDLER_EDITOR::handleCreateItems` populates status and created items,
but never sets the response header. The historical raw reply was not retained;
its combined absent/mismatch error alone did not distinguish the cases. Source
inspection establishes that this version's normal reply is headerless.

The new parser accepts a wholly absent header and records that fact. If a header
exists, its document must exist and match. Overall status, per-item status, count
and type remain strict. Core verification still requires a matching post-read
document, exact returned-object delta and intended topology change. A returned
object alone cannot report applied_verified. Transport resend remains disabled.

The compatibility fix does not change the historic dispatch_completed=false
receipt or make it eligible for current recovery. It must remain blocked. Positive
retesting needs an explicitly coordinated distinct test document; creating a new
binding/ID for this same document to evade its block is prohibited.

## Regression results

- `konnect-core --lib sch_topology`: 78 passed, 2 real-environment tests ignored.
  Includes shared receipt protection, placement/wire guards, both reply-header
  provenance cases, and mismatching post-read document refusal. Failure paths
  explicitly distinguish null / false / true response provenance.
- `konnect-core --lib sch_wiring`: 65 passed.
- `konnect-core --lib sch_components`: 134 passed, 1 rendering test ignored.
  Updated an assertion for the shared envelope's generalized refusal wording;
  it still checks missing workspace and unchanged source.
- `konnect-ipc schematic_wire`: 2 passed (headerless response over NNG with
  explicit request target, plus disconnect without resend).
- `konnect-ipc schematic_write`: 2 passed (strict reply parsing).
- Project hook unit tests: 20 passed.
- `context_mcp_smoke.py`: passed using disposable file copies across four MCP
  processes; persisted baselines, ACK handling and metadata-only diff preserved.
- `recovery_mcp_smoke.py`: passed read/refusal checks on a historical successful
  receipt; no positive recovery was attempted against real state.
- Newly built MCP `get_schematic_write_status` explicitly inspected the above
  unknown wire receipt: status inspected, dispatch_completed=false,
  can_accept_current_state=false. Before/after comparisons verified unchanged
  binding, receipts, sessions, observations, source hashes and hook settings.
- `cargo build -p konnect --locked`: passed. Existing long-lived MCP process was
  not restarted or killed; subprocess probes used the new binary.
- Independent read-only review found no blockers. Its suggested provenance
  assertions were added and the topology suite rerun successfully; agent closed.
- SpecAlign check: valid, zero unresolved findings; only DESIGN-LIVE-WIRE-V1
  changed, with no declared downstream impact. It remains proposed. Review
  registration for that proposed item was refused because runtime requires
  active targets; no automatic acceptance or ledger bypass was attempted.

## Next verification gate

The user saved and closed the first test, then authorized another distinct test
while away. The record below supersedes the previous pending-test gate, not the
historical receipt. General routing remains outside the current slice.

## Second independent live run and coordinate correction

- New workspace/file: `validation/live-wire-compat-smoke/live-wire-compat-smoke.kicad_sch`.
- Created through the existing MCP `create_schematic`, then opened in official
  Eeschema and explicitly live-bound; no original hook rebind.
- Design `27dcb0cd-0a58-4fcf-ac74-5cc6c964bbf5`, root
  `c620b511-ab2e-472e-906a-08aa445c584b` (different document, not a new ID for old state).
- R1 operation `17558600-0231-49c4-8d62-34b6d3dd5e2d` and R2 operation
  `04f848d2-799e-47e4-9df0-997cfbff5f3e` both applied_verified.
- Stale-snapshot request refused without dispatch; file-mode request returned
  typed editor-lock conflict with exact target. Protected files and live snapshot
  were unchanged before proceeding.
- Wire operation `a987ab9b-add2-4881-b617-c10e95345199` created wire
  `6c051f23-dc18-4be8-a334-50328c85a74a`, but receipt is needs_reconciliation,
  dispatch_completed=true, response_document_present=false.
- Exact UUID/geometry/raw-object delta passed; topology oracle rejected the
  expected pin merge. Real IR shows R1.1–R2.1 connected and both pin 2s separate.
- After snapshot `86dbc446b4f0f50b258b55f7e7d06e5c84a0a2e8241923a4c9cad81372d9e58c`.
- A read-only raw geometry probe found native local pin 1 Y=-3810000 nm and pin 2
  Y=3810000 nm, instance Y=76200000 nm. The requested Y=72390000 nm is pin 1;
  subtracting the local offset incorrectly selected pin 2. Fix: checked addition
  of native local X/Y for the already restricted SSO_0/no-mirror slice.
- Independent real before/after IR partition comparison passed even before the
  coordinate correction, isolating this as pin geometry selection, not hash drift.
- Added `cicada_live_wire_{before,after,objects}.json` fixtures in the core tests:
  native data read twice equal, document identity unchanged; no new write issued.
  The raw-item delta had already passed, so removing the sole newly-created line
  reconstructs the test's pre-write object set. Offline fake-backend verification
  now checks literal pin numbers 1/1 and the independently observed post-state.
- Topology/guard/receipt suite: 80 passed, 2 real-environment tests ignored.
- Coordinate-fix build passed; wiring regressions 65 passed, component regressions
  134 passed / 1 render ignored. Four-process context smoke and 20 hook tests
  passed again. A fresh independent reviewer found no actionable issue in the
  coordinate correction or captured-data tests; all review agents were closed.
- Newly built MCP read-only inspection confirms the second receipt is still
  needs_reconciliation with completion evidence, and current live snapshot is
  unchanged. It is eligible for user-reviewed acceptance, but no acceptance was
  called; source and all local store rows remained unchanged during inspection.
- Harness refusal/lazy-store tests: 3 passed. First harness launch stopped before
  MCP startup because fresh stores lazily create the receipt table; fixed the
  read-only empty-history check before the only actual run began.
- Hardened harness requires explicit disposable workspace, refuses retired old
  workspace or any execution history, checks specific file-lock errors plus
  source/live integrity, and only emits success after final checks. Independent
  harness review found no remaining blocker before the actual run.
- Original three-resistor source, user-saved first test source, first test binding,
  receipts, sessions, observations and project hook all match turn-start hashes.

The new test editor remains open and unsaved. No save/undo/retry/ACK/reconciliation
was performed; the script's cross-process successful-wire replay assertions were
not reached. The new receipt has completion evidence, unlike the older unknown
receipt, but accepting current state still requires explicit user review. Do not
set user_reviewed_current_state=true while the user is away. The next positive
live write must wait for that coordination or a separately authorized test.

SpecAlign final check after recording both fixes and their evidence: 70 items,
valid with zero unresolved findings. DESIGN-LIVE-WIRE-V1 and new
EVIDENCE-LIVE-WIRE-V1 remain proposed; no bulk acceptance or review bypass.

## User-reviewed recovery and successful lower wire

The user supplied the current diagram screenshot and explicitly stated it looked
normal and to continue. Explicit live read sequence 9 still matched snapshot
`86dbc446b4f0f50b258b55f7e7d06e5c84a0a2e8241923a4c9cad81372d9e58c`.
Recovery inspection returned receipt revision
`bd8dcc79b898634cf911686abefc006ff19e9f9bc0403d8e7720a628f6dbd6fc`.
`reconcile_schematic_operation` accepted current state with that revision/snapshot
and the actual user review, recording an audit. It returned
`reconciled_current_state`, other_operations_blocked=false, schematic_modified=false,
baseline_advanced=false. No old wire was replayed and its original
needs_reconciliation result was not overwritten. This is the first positive
real-state recovery test, distinct from earlier fixture-only recovery evidence.

The current Codex-exposed `add_wire` schema remains the old file-only signature,
so the new write used the updated project binary over normal stdio MCP:

- New operation: `3042b31e-71e4-403f-b446-bf02e555fbab`.
- Intent: one segment (101.6, 80.01) → (127.0, 80.01) mm, connecting isolated pin 2s.
- Created wire: `3ac3392c-5af5-4722-9ad1-1ee4835270f6`.
- Result: applied_verified, dispatch_completed=true,
  response_document_present=false, no reconciliation required.
- Exact returned object/UUID/geometry, unchanged existing raw objects and
  metadata, and expected pin-network merge all passed the production verifier.
- Live after snapshot: `2d4cb6bd8a487751ed4be99a10289d69b16226aa68ebcdbae4769631afeadf37`.
- Topology revision: `d696daa38ae058e22da1913892912a26b6d16fbce8ba16867e2a3573db53358e`.
- Metadata stayed `ec02663fcd462e669685155f4ddf884779522af8bac22b2c88a76ed409f13d52`.
- Two components, two nets: R1.1–R2.1 and R1.2–R2.2.
- A fresh MCP process called the same successful request: replayed_receipt=true,
  receipt_is_current_state=false, subsequent live snapshot unchanged. No second
  lower wire appeared. The previously recovered operation was never resubmitted.

The one-off followup script stopped after that successful replay at an overly
broad `SELECT * FROM binding` comparison: `head` had legitimately advanced with
observations. A diagnostic also incorrectly assumed zero session rows and compared
Windows extended-path spelling rather than file identity. These were verification
harness defects, not further schematic mutations. No write was rerun to fix them.

The persistent read-only `live_wire_result_smoke.py` now checks design/root UUID
and `Path.samefile`, existing session with null ACK, both operation states, actual
current topology/snapshot, source hashes and full database invariance across the
inspection. It passed with the successful operation above. Earlier finally guards
also verified the original test's store and all protected source/hook hashes.

Independent read-only review found no blocking issue and requested including
`meta` and `deliveries` in invariance checks. Both were added; the final script
passed again, reporting checked database rows and protected files unchanged.
The review agent was closed. This script does not itself replay the wire;
cross-process replay evidence is from the preceding one-off MCP test.

Current editor remains open with two parallel resistors and UNSAVED modifications.
No save, undo, ACK, rebind, direct database update or global setting change occurred.
Only the specifically user-reviewed second receipt was unblocked; the first
unknown receipt is untouched. Routine use of the new live schema through the
long-lived Codex MCP connection still requires reloading that connection.

## Subsequent restart and numeric request identity regression

After Codex restart the live schema was exposed. Direct replay spelled x2 as 127
instead of the original 127.0, and raw request hashing refused it as different:
original hash `f4b646795e7e84b9575d89c9128a5c7d75443dfee20c4bacb7ac2af895d1b68f`,
integer spelling `fcfa499d0990be88e8d3052e58e5f209fd56fe8c4661e3a351ae52c9053fa19e`.
The refusal did not draw another wire. Exact float spelling replay already worked.

The user then reported the editor had exited and requested reopening and testing
the fix. Reopened the same live-wire-compat-smoke file, without deleting locks or
saving/reconstructing unsaved work. Live context sequence 13 confirmed zero
components and snapshot
`dca897ca2b047bd9141fbe7f1a6fd24f471c1fb2d4cac77759b880f4c72cf4ec`.
Earlier two-resistor snapshots above are historical, not the current state.
No evidence yet establishes why the editor exited; do not call it a fixed crash.

Implemented versioned numeric identity for placement x/y/rotation and wire
x1/y1/x2/y2. Unit validation unchanged. Legacy hashes are checked by bounded exact
spelling enumeration, never rewritten. Real argument/snapshot changes still refuse.
Tests cover all 81 signed-zero combinations, large integer precision, omission,
strings, unrelated fields, and success/pending/unknown/reconciled receipt storage
invariance. Independent review identified an unnecessary unit normalization field;
removed it to keep the scope consistent with validation, follow-up found no issues.

Results:

- Core topology/guard/receipt tests: 86 passed, 2 ignored.
- Wiring: 65 passed; components: 134 passed, 1 ignored.
- Project hook: 20 passed; wiring harness safety: 3 passed.
- Four-process context smoke passed; build passed.
- `numeric_receipt_smoke.py` passed normally and with Python `-O`: original
  successful operation replayed with both 127 and 127.0, history-only markers
  present and result identical; 128 refused with the specific identity error.
- Current empty live snapshot stayed unchanged. All tables in the three test
  stores and protected source files/hook config unchanged. No new operation,
  wire, ACK, recovery, save, rebind, or direct DB update.

Editor PID 39868 remained responsive at completion. The running Codex MCP PID
34884 still holds the pre-fix executable (preserved as
`konnect-before-numeric-identity-20260927.exe`); new binary and fresh stdio MCP
processes were tested without killing the old connection. Reload is required for
that long-lived process to adopt the numeric fix. The previous final-state smoke
is not expected to pass on the now-empty diagram; do not rerun writes to recreate
its expected state automatically.

## Direct Codex MCP verification after reload

The user restarted Codex and reported that the editor exits together with Codex;
they explicitly deferred lifecycle changes. This is user-observed correlation,
not an independently diagnosed job/process mechanism. Reopened the same test
schematic (PID 8888). First live context read found no ready IPC endpoint; the
next call through the same long-lived MCP succeeded with observation 14, empty
live snapshot `dca897ca2b047bd9141fbe7f1a6fd24f471c1fb2d4cac77759b880f4c72cf4ec`,
ACK null. No fallback or rebinding.

Direct Codex `add_wire` replay of operation
`3042b31e-71e4-403f-b446-bf02e555fbab` with integer x2=127 now returned the original
successful history with replayed_receipt=true, receipt_is_current_state=false.
Changing x2 to 128 refused specifically as different arguments. A direct status
read confirmed current live geometry remains empty at the same snapshot.
SHA-256 of all three test database files, the current schematic, and project hook
config stayed identical across these calls (baseline taken after context read).
This closes the long-lived connection's numeric-fix reload check. No new write,
save, ACK, recovery, or historical receipt migration occurred.
