# Local label rotation: realtime presentation slice

Implemented `cicada_rotate_label(context_token, item_uuid, rotation_degrees)` and local-label listing in the existing drawing-item reader. Native single-dispatch `UpdateItems` uses the captured document, raw-preserving patches and strict typed reply/readback. Guards remain in the deterministic runtime; no file fallback, save, ACK, undo or label recreation.

Supported: unlocked local labels, including connected ones. Orientation 0/90/180/270 extends text left/up/right/down at the unchanged anchor. KiCad normalizes text angle to 0/90 plus justification. Groups, mirrored labels, labels with custom fields, global/hierarchical labels and anchor movement remain outside this slice. Unexpected raw/electrical changes block subsequent writes for reconciliation.

## Actual native verification

Target `stm32-minimum.kicad_sch`, KiCad 10.99.0.4187 (11152c1ff1), 21 ordinary components. Existing graph and binding preserved.

Roundtrip of MCU-side SWDIO (`e1ecdbee-e21b-4661-a4a6-bd23df14540b`):

| Orientation | Durable operation | Status |
|---|---|---|
| 90 | a0655b16-6e17-8fd8-80d2-526672a125a6 | applied_verified |
| 270 | e0c938a4-8aca-84f3-b49d-aed3ac348cf9 | applied_verified |
| 180 | fa77cf26-c437-8a31-8f73-dbbeab16f4c7 | applied_verified |
| 0 | 03a607ce-7f30-8814-a174-c7002bd32680 | applied_verified |

Before and after roundtrip snapshot both `5fab153015196ec30fe788fe1441fd7f73de9cad22cd8e5d8e432cba31aa8973`. All four checks verified exact reply/raw delta, unchanged topology/metadata and unchanged saved-file digest.

Then retained a layout correction, not a repeat/retry:

- SWDIO -> 180: operation `07d2705b-cb70-82f2-bfd0-e7ba972349d3`.
- MCU-side SWCLK (`540c8676-73db-44bf-aa63-6a4455c82f29`) -> 180: operation `61e39501-1d5a-820e-a994-4ff528af64cf`.
- Both applied_verified; final snapshot `b62154a7e6a5e70bdd7459cffea5c6033c2de50e1c3f53d2affcbf859a8d351c`.
- Native live plot confirms these two texts extend outside U1. Six design annotations still matched. No known blocked write receipts.
- Changes remain unsaved. Saved-file hash unchanged; no ERC run on the unsaved layout is claimed.

Reproducible harness `validation/live_label_rotation_smoke.py` first inspects read-only by default; writing requires explicit mode plus exact expected snapshot. Fixture UUIDs occur only in that test, never production runtime.

Regression: 210 passed / 2 existing ignored in sch_topology; 2 passed IPC schematic_edit. Full upstream suite not claimed green.

Final deployed binary `tooling/konnect-build-v18/debug/konnect.exe`, SHA256 `1ED823457D60FC541972226B9975578BD6C4F2CB128D299F7CB89B614909425B`. Fresh-process final-binary roundtrip 180->90->270->0->180 also verified exact restoration to `b62154a7e6a5e70bdd7459cffea5c6033c2de50e1c3f53d2affcbf859a8d351c`, unchanged topology and saved file. Durable operations: `b2405e13-7286-8756-9d30-4c2dfb39ca69`, `80ed971d-527f-83cb-956e-e5257f0a0f2d`, `d5061e5e-57d3-8d63-ba62-84a81f34be80`, `7193a645-41c7-8212-91c6-68437f7a7257`.

Project-only `.codex/config.toml` now points to v18. The already-running host MCP does not hot-reload; reconnect/restart required for its new catalogue. Existing version directories retained. Project skill updated generically and validated; no circuit-specific recipe in skill.

Independent read-only review found no supported blocking defect, but identified missing native evidence for custom-label fields/autoplace effects and an internally self-consistent rotation fixture. The pinned native SetSpinStyle source and actual four-direction connected-label roundtrip address the mapping/readback question for the tested ordinary labels. Custom-label fields now refuse before dispatch until their native side effects are separately tested; synthetic opaque/autoplace preservation is not presented as native custom-field validation.

## Still unresolved / deferred

- Power-symbol orientation/fields and label anchor movement.
- Global and hierarchical label rotation.
- Remaining visible PWR_FLAG/GND/connector overlaps. In the native preview R3 Value still appears vertical despite its earlier native field angle=0; reconcile screen-vs-symbol-relative field rotation before claiming that visual correction complete.
- No generic layout engine or obstacle avoidance was added.
