# Functional-block layout

AI chooses functional regions, coordinates, orientation, and connection expression. Runtime handles actual pin coordinates and write protection, not an automatic layout engine.

- Arrange compact regions with space between them. Derive region count and size from the circuit; do not impose a fixed development-board template. Preserve existing layout unless the task requires changing it.
- Prefer short direct wiring inside a block and clear net labels between blocks. Use labels inside a block when direct wiring becomes confusing, but keep feedback, crystal loads, decoupling, and power paths visually understandable. Do not label every pin merely to avoid thinking about wiring.
- Estimate placement from actual symbol dimensions and pin distribution, leaving room for fields, labels, and wires. Use millimetres and the tool's 1.27 mm grid. Large symbols and interfaces need more space; do not apply a universal component spacing.
- Use stable, distinct signal names. Local labels are normally sufficient for regions on one page; global labels and power symbols follow actual signal scope. Crossing a functional region is not crossing a schematic sheet. Replace a wire with a label only when electrical semantics are equivalent.
- Plan placement and orientation before connecting. Do not disconnect or recreate already-connected components merely to improve appearance. Unsupported boxes can be represented by whitespace and ordinary text headings, not invented tools.

After meaningful operation groups, inspect `cicada_preview_schematic(context_token)` for overlap, wires crossing bodies, and density. It plots the live KiCad schematic including unsaved edits; it does not capture the desktop/window or require restoring a minimized editor. Current scope: single page, default variant, no page frame or selection highlight, A4-scaled output cropped to content—not the current editor viewport.

Preview uses before/after sampling, not an atomic capture. It cannot detect a change subsequently undone during the sampling interval; theme, font and page settings are not fixed by the context token. Respect returned provenance/consistency diagnostics. A preview does not grant write permission.

Use images for readability and actual topology/netlists for connectivity. A visually touching line is not connectivity proof. If plotting is refused, observe again or report the missing visual check; do not save, change variant, capture the desktop, or switch to saved-file rendering to pretend live verification succeeded. Saved-file rendering represents only saved state.

See [realtime tool boundaries](realtime-tools.md) before geometry edits. There is no general automatic obstacle-avoidance capability.
