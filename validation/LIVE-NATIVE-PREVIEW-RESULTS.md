# Native live schematic preview

## Implementation

`cicada_preview_schematic(context_token)` uses KiCad IPC
`kiapi.schematic.jobs.RunSchematicJobExportPng`, not desktop/window capture,
`SaveDocumentToString`, or `kicad-cli` saved-file export. The request targets the
observed root document, single-sheet mode, empty/default variant, bounded A4
output at 300 dpi, no drawing-sheet override or border. The generated PNG is
decoded with byte/dimension/allocation limits, flattened onto white and cropped
to ink bounds with padding. The tool returns compact provenance plus MCP image
content; temporary native output is owned and cleaned by the runtime.

Only an existing, unexpired live observation token is accepted. Snapshot,
root/document and known selection fingerprints are checked before and after;
named variants refuse rather than being switched. Export dispatch has no
transport replay. No save, ACK, file fallback, rebind, selection mutation or
window restoration is performed.

The snapshot identifies bracketed **items/topology**, not all rendering inputs.
Page size/orientation, theme/fonts and project variables are current at native
export and not pinned by the token. Preview provenance explicitly reports
non-atomic sampling and the inability to detect transient A→B→A edits. No claim
of an atomic image-to-revision association is made. Crop bounds use native alpha
coverage before flattening, preserving pale/white content and antialiased edges;
opaque backgrounds conservatively retain the entire page.

## Native implementation caveats

Source inspected at installed commit `11152c1ff14d30d7dd6ea690e339c7ea9f0e8f5b`:

- [GUI getSchematic](https://github.com/KiCad/kicad-source-mirror/blob/11152c1ff14d30d7dd6ea690e339c7ea9f0e8f5b/eeschema/eeschema_jobs_handler.cpp#L239)
  uses the open editor's in-memory model, including unsaved edits.
- [Native plotting](https://github.com/KiCad/kicad-source-mirror/blob/11152c1ff14d30d7dd6ea690e339c7ea9f0e8f5b/eeschema/sch_plotter.cpp#L712)
  normally restores current-sheet bookkeeping. It refreshes render caches and
  screen references; this is **not a claim of zero internal state effects**.
  Render initialization also loads the native drawing-sheet singleton.
- [Plot variant handling](https://github.com/KiCad/kicad-source-mirror/blob/11152c1ff14d30d7dd6ea690e339c7ea9f0e8f5b/eeschema/sch_plotter.cpp#L1129)
  switches/restores variants; default-only with empty request avoids intentionally
  switching a user's named variant. Pre/post checks detect observed changes but
  are not a lock or a guarantee against transient ABA edits between samples.
- Native exception paths are not generally transactionally restored. First
  slice uses the same single root and a unique absolute valid output path. On
  failure it does not retry, restore user state, or substitute an old image.

This is a semantic page preview, not viewport pixels: no grid, selection
highlight or desktop content. Off-page drawing can be clipped by native page
plotting. Cross-platform Rust/protobuf/native job implementation; Windows live
testing does **not** certify macOS support on an untested build.

## Validation

Run `python validation/live_native_preview_smoke.py --require-minimized` with
the bound disposable `live-common-edit-smoke` already open and minimized. This
checks window state only, without reading screen pixels or restoring it.

Evidence: `LIVE-NATIVE-PREVIEW.png`, `LIVE-NATIVE-PREVIEW-RESULT.json`.
Live state has R2 and a dangling wire; saved file still has R1 and R2. The live
PNG must show the live state, while source-file hash, live snapshot, empty
selection fingerprint and minimized state remain unchanged. Unknown tokens
refuse. Nonempty selection and macOS remain separate unperformed live tests.

Unit tests cover strict typed plot response, bounded single-sheet request,
owned output-path refusal, selection-clock exclusion, crop and white flatten.
Mock transport test drops an export reply after receipt and verifies no second
plot request is sent.

Final 2026-09-30 validation: 177 topology unit tests passed (2 ignored),
84 IPC unit tests passed (1 ignored), export-disconnect mock passed. Final
native preview was regenerated after review fixes: 577×156, live R2 only,
snapshot/empty selection/disk hash unchanged, editor remained minimized.
Project skill validator and MCP startup/file-topology smoke passed. Independent
review findings were addressed by explicit non-atomic provenance and native
alpha coverage cropping. Project-only MCP executable moved to build v8; the
currently connected Codex process still uses v7 until restart/reconnect.

## Codex reconnect acceptance (2026-09-30)

After the user restarted Codex, `cicada_preview_schematic` was present in the
actual connected tool catalogue. Initial explicit live context read refused
because no IPC endpoint was available. The existing bound test file was opened
directly with `eeschema.exe` (no computer-use, save, file fallback or rebind).
The same connected MCP then successfully read the live context.

Direct Codex calls to `cicada_observe_live` → `cicada_preview_schematic` →
`cicada_observe_live` returned a 577×156 native PNG with R2 and a dangling wire.
Snapshot `ef471d585f9fba0e169f1e636df1973d395d078156e99cc4c0c787670508813a`
and empty selection fingerprint were identical before and after, and matched
preview provenance. Source-file SHA-256 remained
`1945169123c585909b362b5440cfe4c4cfb919a09d572270e758586c61d13d1d`.
No graph writes, save, ACK, selection mutation, or global configuration changes
were performed. The editor was left running. This closes the **actual Codex
connection reload** acceptance item, rather than substituting a standalone MCP
subprocess test. The earlier minimized-window test remains separate evidence;
this reconnect check did not manipulate the window state.
