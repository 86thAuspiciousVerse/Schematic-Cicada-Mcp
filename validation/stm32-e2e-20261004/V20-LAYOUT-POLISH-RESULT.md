# v20 host-connected layout polish

2026-10-05: opened the explicitly bound `stm32-minimum.kicad_sch` using the native editor executable, without computer-use. The reconnected host catalogue exposes the v20 power-presentation, ordinary field-layout and local-label rotation tools.

Read and incorporated live topology, empty selection and all six matched design-annotation indexes before acknowledging the delivered context. Initial reopened snapshot: `4a134646d98be69f80237d7c6013c560c4cec2e23700ec1193efd711148b264c`. Its semantic topology and metadata matched the prior acknowledged live state; raw snapshot differed after reopening.

## Changes and verification

15 host MCP writes, including visual refinements, all returned `applied_verified`, `requires_reconciliation=false` and a next context token. No direct IPC writes, file edits, save, undo or rebinding were used.

- J1: adjusted +5V/GND directions and captions to separate the closely spaced power pins.
- J2: directed GND outward and separated its caption from the reset label and connector value.
- U1: directed the two ground symbols outward, separated GND captions, and moved Reference/Value text away from the power-symbol bodies.
- R3: made Reference/Value horizontal and separated their anchors; changed the oscillator-side OSC_OUT local label to extend right, keeping its anchor and name.

Three native live PNG plot previews were inspected during adjustment. They are schematic exports, not desktop or window screenshots. The targeted text overlaps improved; this is not a claim of whole-sheet automatic collision detection or finalized electrical design.

Final snapshot: `a7c10422d88282152ffb2bfb44c1309109950264d6396515a4535b79890230b2`.

Final full live read matched the initial read exactly for ordinary components, pins, nets and power-symbol attachment evidence. All six annotations remained matched; selection was empty. The final delivery was incorporated and acknowledged.

Saved-file SHA256 remained `8B70600FCE6A991B009F8F6F085ED98F322FF5B321A8132BDEF9AFA76EA3053D` across the observed edit interval. These presentation changes are unsaved. No new saved-file ERC was run; provisional crystal/capacitor/resistor choices remain provisional. Native symbol graphics and pin-number spacing can still be refined, but this pass did not move connected anchors or reconstruct wiring for appearance.

## User-saved follow-up

The user subsequently saved the document. The live snapshot remained `a7c10422d88282152ffb2bfb44c1309109950264d6396515a4535b79890230b2`, with no topology or metadata differences, empty selection and all six annotations matched. Saved U1/R3 and power-caption field coordinates were checked against the applied changes. Saved-file SHA256 is now `36BC7869E7AC2F55DFE8A78C41547E03E20165B5B60B9D4EE937692F5620E52B`.

`run_erc` on this exact saved schematic, with minimum severity `info`, returned total 0, errors 0, warnings 0 and no violations. This completes the saved-file ERC follow-up, not qualification of the provisional component choices or proof of whole-system acceptance.
