# Design rationale on the derived view

`get_schematic_context` / `cicada_observe_live` return `annotations` alongside `view`. Actual circuit facts come from KiCad; rationale comes from persistent project annotations. Default is at most 20 lightweight indexes, selection-related first then review items, without full bodies. When truncated, paginate `cicada_read_design_annotation(context_token, offset, limit)`; use `id` for body and old/current dependency values. A selected wire projects to its whole electrical net for explanation only.

## Record meaningful choices

After an operation group, once actual objects/connections exist and have been verified, main may use `cicada_edit_design_annotation(action="put")` to record important implemented choices. One rationale can target many objects; one object can have many rationales. Avoid one note per coordinate/segment. Annotations are not private chain-of-thought, execution history or the device library. Receipts retain execution evidence; do not put full rationale into every drawing call. No pre-decision automatic operation-ID binding is claimed.

Provide stable `id`, `title`, concise `reason`, `targets` and explicit `dependencies`. Targets use references and optional units/pins; runtime stores actual UUID+unit/pin identities. Reference rename retains the object; same-name reconstruction does not inherit old rationale. Never guess UUIDs or persist derived net IDs as permanent targets. Targets say what to explain; dependencies say what observable facts the rationale requires.

Choose dependencies by meaning: `component_field` for lib_id/value/footprint/reference, `connected` for two exact pins sharing a net, `net_members` for the whole member set, `net_name` for explicit signal names. Do not unnecessarily bind all net members, but do not omit a value/connection essential to the reason. `sources` locates real evidence and `conditions` records external assumptions; runtime does not verify those external facts.

Use `origin=design_decision` for genuine choices made here. Use `origin=analysis` for post-hoc interpretations of imported diagrams and distinguish inference from original intent. Explanation-only requests do not grant persistent annotation or schematic-write authority.

## Power dependencies

`view.power_symbols` is separate source-object evidence, not ordinary component/pin membership. `power_symbol_field` dependencies can reference actual power-symbol reference/unit, never pin; runtime resolves UUID. Fields: `present`, `lib_id`, `value`, `footprint`, `reference`, `connected_pins`. Presence alone cannot prove the right net. Where placement matters, observe `connected_pins`: ordinary PinIds sharing the net, not segments or permanent net identity.

Same-name/different-UUID replacement cannot inherit dependencies; same-UUID undo can match again. The supported hidden-reference slice does not identify arbitrary custom symbols as ERC output drivers. Live single-pin connectivity can use native netlist evidence; saved-file/unassociated/multi-pin cases may return `connected_pins=null` (unknown), not empty. Missing `power_symbols` in older views is also unobserved. Unknown dependencies cannot be created/rebound as verified; existing rationale needs review. Empty connected-pins lists mean no ordinary pins on the net, not necessarily no wire/floating symbol.

Targets currently remain ordinary components/pins. Direct power-symbol selection explanation, generic power-role classification and file-side power connectivity projection are not fully covered. Confirm the serving MCP version rather than bypassing an older connection.

## Explain, revise and acknowledge

- `matched`: declared targets/dependencies match observed state, not electrical/source/external-condition proof.
- `needs_review`: missing some targets or changed dependencies; read detail, inspect the circuit, then revise or explicitly accept new dependencies.
- `dormant`: all explanation targets disappeared; retained but not a current valid explanation. Same-UUID restoration can project it again, without reconstructing the old circuit.

Editing reason/title/sources/conditions alone does not refresh dependency baselines. Genuine acceptance uses `action="rebind", accept_current=true`; target/dependency changes also require explicit acceptance. Never clear review merely to remove a warning. `action="remove"` deletes only the chosen annotation, not components, other rationales or receipts. Dormant notes need not be immediately purged; explicit cleanup evaluates each note, not all shared associations.

Human/AI edits use the same projection; do not infer the actor. Annotation content/status revisions are distinct from topology/metadata fingerprints. Annotation writes still check live target/token snapshots; after refusal observe again. Sampling is not a mutex.

Hooks include compact topology/property/selection/annotation changes and review counts, not rationale bodies. Main incorporates view/selection/annotations before ACKing that reread's delivery. ACK confirms its frozen combined view and must not consume later rationale changes.
