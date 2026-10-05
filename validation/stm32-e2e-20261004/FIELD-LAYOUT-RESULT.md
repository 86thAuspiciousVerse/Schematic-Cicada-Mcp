# Realtime field_placements — first presentation slice

The existing `cicada_set_fields` facade now accepts the upstream `field_placements` vocabulary. No separate layout engine or new field-layout tool was introduced. Value/Footprint string writes remain compatible.

Supported standard fields: Reference, Value, Footprint. Each placement may supply absolute x/y mm on the existing 1.27mm grid, rotation 0/90/180/270, and hide boolean; omitted members are retained. Only the captured field leaves and symbol fields_autoplaced flag are patched. Manual layout clears fields_autoplaced. Symbol body, pins, library identity, values and opaque native bytes remain unchanged unless Value/Footprint string changes were explicitly included.

Bound target/snapshot/endpoint, durable single-dispatch receipt, definition-less symbol update and exact native reply/readback are reused. Complete topology/pin membership is unchanged. Connected ordinary symbols are supported for field-only edits. Locked, multi-unit, power-symbol and custom-field cases remain outside this slice; any Group in the drawing is refused until entered-group state can be established. Missing/ambiguous protobuf paths fail before dispatch rather than serializing a partial object.

## Evidence

- Topology regression: 204 passed, two existing ignored tests.
- New coverage checks connected-symbol field layout, unrelated native delta refusal, group/stale refusal, visibility tag4, autoplace tag21, fixed64 angle encoding/default removal/opaque siblings/wrong types, and placement intent identity. Nested numeric JSON spelling remains exact in this first slice; top-level legacy numeric normalization is not advertised for nested placements.
- Fresh MCP process: C2 Value position moved to (91.44,57.15), angle0, visible. Applied_verified; no topology or component-metadata changes.
- Native round trip on C2 Value: rotate90/hide, then rotate0/show. Both verified and exact source snapshot restored to the post-position state. Evidence: `field-layout-roundtrip.json`.
- Final build native smoke: R3 Value moved to (97.79,165.1), angle0, visible. Applied_verified, no electrical changes. Evidence: `field-layout-r3.json`.
- All four actual writes leave saved schematic SHA256 unchanged. No save, rebind, ACK, global undo, file-writing fallback or retry was used by the harness. C2 and R3 presentation adjustments remain unsaved in the editor.
- Native live preview used after C2 tests; not desktop/window capture. Other label/power overlaps remain; this is not complete visual acceptance.
- Independent static review found no blocking issue. Optional visibility, angle and identity coverage suggestions were incorporated. Reviewer was closed afterward.
- Project skill updated only with generic field-layout guidance using skill-creator; validation passed. No circuit-specific rules added.

Final binary SHA256: `3F8287E4014851712475E8372159536EABC4EE5FD9FE2A09B30A28E5D24EE8F1`. Copied unchanged to `tooling/konnect-build-v17/debug/konnect.exe`; only project `.codex/config.toml` selects it. The desktop's current connection still serves v16 until restart/reconnect. Fresh-process live checks are not claimed as desktop catalogue refresh.

## Remaining work

This slice does NOT implement realtime label rotation, label-anchor movement, power-symbol orientation/fields, resetting field positions from library anchors, or custom/multi-unit field placement. Label rotation and power-symbol orientation are subsequent slices; label-anchor movement must remain an electrical edit, not be treated as pure presentation.
