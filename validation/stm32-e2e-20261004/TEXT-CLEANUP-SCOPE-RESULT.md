# Text-only cleanup scope correction

## Cause and change

The common-edit preflight used the electrical cleanup guard for all four actions. This blocked an ordinary title on the STM32 test graph because unrelated wires were collinear and touching.

The installed KiCad commit gates connection cleanup on staged electrical changes: [SCH_COMMIT::Push](https://github.com/KiCad/kicad-source-mirror/blob/11152c1ff14d30d7dd6ea690e339c7ea9f0e8f5b/eeschema/sch_commit.cpp), [base IsConnectable](https://github.com/KiCad/kicad-source-mirror/blob/11152c1ff14d30d7dd6ea690e339c7ea9f0e8f5b/eeschema/sch_item.h), and [plain SCH_TEXT](https://github.com/KiCad/kicad-source-mirror/blob/11152c1ff14d30d7dd6ea690e339c7ea9f0e8f5b/eeschema/sch_text.h). Ordinary text does not opt into electrical connectivity. API text creation also does not set the symbol-update connectivity flag in [the handler](https://github.com/KiCad/kicad-source-mirror/blob/11152c1ff14d30d7dd6ea690e339c7ea9f0e8f5b/eeschema/api/api_handler_sch.cpp).

`common_edit.rs` now applies cleanup_guard only to delete_component/delete_wire, not add_text/delete_text. Target completeness, current snapshot, exact document, group membership/entered-group restrictions, text object type/lock, single dispatch, full raw-object delta and topology/metadata readback remain mandatory. This is not approval of native cascades. Unexpected wire cleanup still produces reconciliation, never verified success.

## Verification

- Common-edit unit tests: 11 passed.
- Topology regression: 200 passed, two existing ignored tests.
- IPC library regression: 84 passed, one existing ignored test.
- Native live test using a fresh built MCP process against the explicitly bound STM32 graph: add one temporary note, read it, delete that same UUID. Both operations applied_verified; actual collinear touching wires were required by the test and stayed unchanged. Final snapshot exactly equals the initial snapshot. Saved schematic hash did not change. No save, rebind, ACK, undo, retry or electrical edit.
- Regression additionally admits notes with unrelated junction/diagonal geometry, rejects unexpected raw-object changes even when topology is equal, and keeps electrical deletion/stale-context refusals. Existing group restrictions continue to pass.

Evidence: `text-cleanup-scope-live.json`; reproducible one-shot harness: `validation/live_text_cleanup_scope_smoke.py`. Do not rerun a partial or completed write sequence blindly. This targeted run does not claim the entire crate's unrelated catalogue tests pass.

Built executable SHA256: `D3102A7B70D0928FCBCAD837A2F1E7364036954188924FFFE13D4CB819452273`.

Independent read-only review found no concrete blocker and confirmed the cleanup distinction. With the native connectivity engine enabled, text can trigger a connectivity refresh, but this uses NO_CLEANUP rather than geometry cleanup. A dedicated engine-enabled live test remains optional coverage, not something validated by this smoke run. Expected undo/document-dirty side effects are not suppressed.

The verified executable was copied to `tooling/konnect-build-v16/debug/konnect.exe` with identical SHA256. Only project `.codex/config.toml` was changed. The current desktop MCP process remains v15 until reconnect/restart; the successful live test above used a separate fresh process with the tested binary. Old versioned builds were retained.

Visual label/value/power-symbol overlap remains separate work; this change does not add layout controls.
