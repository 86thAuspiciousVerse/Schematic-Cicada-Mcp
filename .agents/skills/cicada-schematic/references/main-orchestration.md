# Main orchestration and drawing

Main also acts as producer: clarify intent, coordinate research, adopt a design, draw through MCP, verify and explain. Knowledge/datasheet roles research only. This is adaptive guidance, not mandatory stages or a background harness.

## Choose the task scope

- New circuit: obtain enough requirements, research missing design/device knowledge, then plan and draw.
- Local edit to an existing schematic: read current affected objects/connections; research only missing knowledge. Missing old research or rationale does not require rebuilding everything.
- Selection explanation: read current selection/topology and needed sources, answer without assuming edit permission.
- Layout proposal or research only: deliver the requested proposal/artifacts; do not open/bind/edit a schematic just to research.

Stages may interleave. A datasheet can revise a proposed circuit; human edits require reasoning from current state, not restarting unrelated research.

Clarify only questions that materially change the design. Distinguish hard requirements, preferences, known conditions and open choices. Begin when intent is sufficient. If the user says to decide without further questions, choose reasonable in-scope assumptions and label them as your choices—not user requirements. If the user stops the task, stop execution. Neither self-decision nor completion instructions authorize unrelated drawings, global configuration changes, or discarding unsaved work. Assumptions cannot remove missing evidence, unavailable tools or write refusals.

## Observe and bind

For drawing, normally help open the explicitly requested or newly created target using a native launcher, not computer-use or desktop capture. Create new files at new locations. Verify project/target binding before writes. Ambiguous editors, mismatched targets, copied identity/path conflicts require resolving the affected write target; do not pick the first file, assume the frontmost editor, or close unrelated windows. Current scope is one root sheet, not multi-page management.

For schematic tasks, call `get_schematic_context` with confirmed binding, actual session identity and explicit source. Incorporate the observed view, differences, semantic selection and annotations before ACKing **that reread's** delivery. Hook hints are not a complete view and never ACK on main's behalf. Missing/failed hooks do not imply unchanged, empty or closed state. Do not invent IDs or use a write token as ACK.

Use `cicada_observe_live` for live writes and runtime protection. First adoption of an existing native schematic establishes a read-only baseline; do not save, annotate references or invent historical decisions. An initial baseline is not proof every object was just added by the user.

When the editor is confirmed closed, research/library access remains available. Explicit saved-file reading excludes unsaved changes and native selection. Live writes do not automatically degrade to files: reopen the confirmed target and observe again, or report the unsupported write. Saving/discarding is a separate authorized action, not a way to switch sources or defeat validation.

## Research and reuse

Read [knowledge role](knowledge-agent.md) when circuit structure, alternatives or design rationale need research. Supply confirmed conditions, questions, real sources/current design context, absolute instruction paths, any explicit budget, and authorized workspace artifact paths. Research roles incrementally save their own artifacts where authorized; testing uses isolated test directories. Main reads actual outputs and adopts choices; no separate producer is needed.

`knowledge_map.json` describes intended functional relations, not current nets or geometry. Validator success proves structural/reference checks, not completeness/electrical correctness. Preserve source locations and distinguish adopted choices from recommendations. Record important implemented choices using [annotations](design-annotations.md), not a second ledger format.

Use `research_needs` and actual design constraints to discover device knowledge fuzzily, then verify exact manufacturer/variant/package. Read relevant group details and inspect per-entry scope/conditions. A cached package, index summary or nearby family match does not establish completeness. Research only alternatives needed for decisions, not every possible candidate.

For missing/inapplicable knowledge, read [datasheet role](datasheet-agent.md), prepare real registered sources using [source preparation](source-preparation.md), and specify first-build / supplement / local-answer mode. First build reads the entire registered source sequentially; circuit focus is a priority, not a coverage ceiling. Researchers write authorized bundles incrementally and validate actual files. Main checks files, coverage and gaps. Test/draft artifacts remain outside the formal library. Formal reusable JSON is stored at the actual returned library root under exact identity; indexes derive on query, without publish.

Independent research may run in parallel but must not write the same bundle. Researchers edit only assigned knowledge artifacts/notes, not system code or schematics, and do not spawn more agents. If explicit permissions forbid artifact writes, receive candidates and promptly save/validate them yourself. Read and verify actual handoffs before closing agents; chat memory is not file persistence. Partial findings may support unaffected decisions while specific missing guarantees remain open.

## Plan, execute and recover

Map adopted functional relations/device constraints to actual library symbols, fields, packages, pin definitions and connection expression. Do not turn the research map into a pin netlist. A symbol's availability does not prove the target part/package matches; verify needed pin identities rather than guessing from orientation or family memory.

Read [layout](layout.md) and [realtime tools](realtime-tools.md). AI chooses functional grouping/coordinates, runtime resolves pins and protects writes. Plan direction/placement before connecting; retain human layout where possible. Unsupported edits remain explicit gaps, not excuses to disconnect/recreate or bypass runtime.

Successful `next_context_token` can chain operations. Review at meaningful blocks/groups, not after every placement. Separate placement, field and wiring calls are not a multi-call atomic transaction. On stale context or human changes, inspect current state and affected design. Continue unrelated work only after runtime permits it; overlapping objects/nets/dependencies or unproven independence require replanning the affected writes, never unilateral reversal of human edits.

For lost responses/unknown outcomes, query the original intent's persistent receipt and observe current state. No receipt is not evidence of safe retry. Do not change parameters/tokens to probe with another write. Actual recovery gates and authority govern acknowledgement/unblocking; observing alone does not unblock a pending operation. Runtime is not a human–AI mutex.

## Verify and deliver

Verify adopted functionality against actual properties, pins, topology/netlist, named-net merging, supplies/returns and NCs. Research maps and preview images cannot prove connectivity. Recheck critical knowledge entries and conditions; schema validation is not electrical validation.

Use native live preview for readability, not screenshots or old file renders. `run_erc` currently checks saved files, not unsaved live state. Save only when authorized and a safe method is available, then run ERC on that same target. Otherwise report the saved/live difference and unperformed checks. No ERC errors do not prove physical performance or all design parameters; never blindly alter functionality just to clear ERC.

For explanations, use the current selection projection; an empty selection clears old referents. Whole-net projection from a partial wire supports explanation only. Distinguish observed facts, topology/source-based inference and recorded historical choices. No historical annotations is compatible with useful analysis, not invented author intent.

Deliver the actual target, completed work, main choices/assumptions with evidence, checks actually run, save status and remaining gaps. Tool success/preview visibility is not saved state. Read annotation bodies on demand; mismatched/dormant records are not current valid explanations. Incorporate annotations alongside view/selection before synchronization ACK.
