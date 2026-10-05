# Realtime power-symbol presentation validation

Validated 2026-10-05 on KiCad 10.99.0.4187, pinned native API commit `11152c1ff14d30d7dd6ea690e339c7ea9f0e8f5b`.

## Implementation

`cicada_adjust_power_symbol` extends the existing protected edit runtime. It accepts a context token, power reference, optional absolute quarter-turn rotation and optional Reference/Value field placements. It does not expose symbol movement, network renaming, value replacement, footprint changes or electrical-type changes.

Preflight requires a single-unit global power symbol, a single active pin at the local origin, known attachment information, and an unlocked, nonmirrored supported native object. Hidden references remain hidden. Fields are laid out after rotation; explicit field rotation uses drawing-axis semantics. The runtime issues native UpdateItems, then verifies the exact raw replacement and unchanged ordinary components, pins, nets and power attachment members. Uncertain outcomes require reconciliation; there is no save or file-write fallback.

## Tests

- Topology module suite: 216 passed, 2 existing ignored.
- Independent read-only review: no blocking findings; 9 related existing pure-memory tests passed. Reviewer did not manipulate the live document.
- `validation/live_power_presentation_smoke.py` exercised real native writes through a fresh MCP process.
- `#FLG02`: 0 → 90 → 180 → 270 → 0, all four writes applied_verified; exact original raw snapshot restored.
- `#PWR01` GND attached to the stacked MCU ground pins: the same four-orientation roundtrip, all applied_verified; exact original snapshot restored.
- Both roundtrips preserved topology, metadata, all power attachment members and the saved file.

Initial/restored snapshot: `41b0eb75708ade9904e4383f5f574072c93e27d6a64ea836fe0b75fba9c4612c`.

## Retained visual adjustment

On the same STM32 test document, `#FLG02` was rotated to 180 degrees without moving its anchor `(210.82, 39.37)` mm. Its Value field was placed at `(215.9, 44.45)` mm with horizontal drawing axis. Operation `b19ac0fb-a8a9-8aa5-89a2-1ad75bc20962` returned applied_verified.

Final live snapshot: `ac6e46e30314586d60935975e84d42766aa53e4cb57aedbefb69d66c996e563c`.

Native live plot preview confirmed that the flag body and caption now sit below/right of the capacitor area, improving the overlap. No desktop/window screenshot was used. Changes remain unsaved; saved-file SHA256 stayed `96F495BC6704D6D7926F945DF38ECFF878852727778DCF7ED821212C172D817E`.

## Boundaries

This is not automatic layout or collision avoidance. Connector power captions, MCU ground captions and oscillator-area text still need visual refinement. This report does not claim new ERC results for the unsaved presentation changes, complete layout acceptance or final qualification of provisional circuit values. The project-local v20 executable exposes the new tool after MCP reconnect/restart; the existing host connection may retain an older catalogue.
