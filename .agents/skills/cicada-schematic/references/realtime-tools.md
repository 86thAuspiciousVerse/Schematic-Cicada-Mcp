# Realtime tool boundaries

Use actual schemas from the connected MCP build. These notes describe the tested slices, not permission to call unavailable tools. Topology does not contain complete symbol/field geometry. All writes require current context; protected operations must not fall back to upstream file writes.

## Placement and ordinary components

- `cicada_observe_live` returns observed topology and a short-lived context token. Successful writes may return `next_context_token` for chaining; observing is distinct from synchronization delivery ACK.
- `cicada_place_component` takes library ID, reference, x/y. Set value and footprint with `cicada_set_fields`; placement has no rotation parameter.
- `cicada_move_component(reference, x, y)` uses absolute positions; `cicada_rotate_component(reference, rotation_degrees)` uses absolute 0/90/180/270° orientation. Supported move/rotate slice: unlocked, unmirrored, single-unit ordinary components, all pins isolated, unnamed, unconnected, and without NC. No custom fields or drag-with-wires. Standard field anchors travel with the symbol; text angles are preserved.
- `cicada_set_fields` supports standard values/footprints and, in capable builds, `field_placements` for `Reference`, `Value`, `Footprint`: absolute x/y, quarter-turn rotation, hide. Omitted properties stay unchanged. Field-only layout does not move the component or connectivity, so connected components need not be disconnected. Current slice excludes locked/multi-unit components, custom fields, groups and power-symbol fields.
- Field rotation is a readable text axis: 0/180 horizontal, 90/270 vertical. Runtime converts this to KiCad's parent-relative representation. Do not compensate for parent orientation yourself; omitting rotation preserves the old angle. Do not assume this semantic on an older build.

## Wiring, labels and power symbols

- `cicada_connect_pins` takes references and pin numbers; runtime resolves endpoints. Current paths are straight or one bend, with `horizontal_first` / `vertical_first`. No arbitrary multi-bend path or symbol-body avoidance. Do not pass guessed pin coordinates.
- `cicada_add_local_label` / `cicada_add_global_label` attach at supported pin anchors, not arbitrary wire points. Respect names, existing named nets, occupancy, and supported symbol restrictions; label substitution cannot bypass a write gate.
- `cicada_list_drawing_items(kind:"label")` can locate supported local labels. `cicada_rotate_label(item_uuid, rotation_degrees)` retains anchor/name/topology. Label extension: 0 left, 90 up, 180 right, 270 down—not field text-axis semantics. Current slice excludes locked/mirrored/grouped/custom-field, global and hierarchical labels. Same-name labels still have different UUIDs.
- `cicada_adjust_power_symbol(reference, rotation_degrees?, field_placements?)` uses references from `view.power_symbols`. It adjusts quarter-turn orientation and `Reference`/`Value` fields while retaining electrical anchor, name, and connection; no move, rename or electrical-type change. A hidden reference cannot be shown. Standard anchors rotate with the body; explicitly request readable field axes when needed. Current slice: unlocked, unmirrored, ungrouped, no custom fields, single-unit global power symbol/flag with one effective pin at its origin and known connectivity. Other cases must be refused, not reconstructed to bypass restrictions.

## Text and deletion

- `cicada_add_text` adds non-electrical notes/region headings, currently 1.27 mm size and 0° orientation on the grid. Text is not a label or net name.
- `cicada_list_drawing_items` returns native wire-segment/text/supported local-label UUIDs, positions and content. It is not a complete geometry model or screenshot.
- `cicada_delete_component(reference)` retains wires; `cicada_delete_wire(item_uuid)` deletes exactly one native segment; `cicada_delete_text(item_uuid)` deletes only that text. Whole-net selection projection never implies whole-net deletion. Groups, junctions, native cleanup effects, and some named/complex geometry remain conservatively limited; act on returned refusals.

Do not save, rebind, switch target, disconnect, or recreate objects for cosmetic reasons without task authority. On stale context, interface failure, refusal, or unknown outcome, reread/query the original receipt as appropriate; do not blindly resend under a new identity. Historical receipts are execution evidence, not current state or new write permission.
