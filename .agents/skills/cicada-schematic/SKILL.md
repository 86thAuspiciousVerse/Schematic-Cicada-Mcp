---
name: cicada-schematic
description: Research circuit designs, read datasheets, maintain device knowledge, and generate or revise KiCad schematics with this project's MCP. Provides role orchestration and functional-block layout guidance; not for PCB layout or system source-code development.
---

# Cicada Schematic

Project-scoped guidance for a schematic research and human–AI collaboration system. Main also performs the producer's work; research roles do not edit schematics. This skill guides the host agent, not a background scheduler or an MCP-internal LLM harness. It does not change permissions, binding, trust, or runtime protection. Research-only tasks need no editor.

## Load only the relevant guidance

- **Generate, revise, or explain a schematic:** read [main orchestration](references/main-orchestration.md). Choose the needed stages rather than rerunning all research for every edit.
- **Research circuit structure or alternatives:** read [knowledge role](references/knowledge-agent.md). Provide confirmed requirements, real references, and an authorized artifact directory. Research outputs describe intended design, not observed topology.
- **Read or extract a datasheet:** read [datasheet reading](references/datasheet-reading.md). First-time knowledge creation uses sequential, chunked reading of the entire registered document, with incremental files—not keyword-only extraction of the current circuit's needs.
- **Delegate datasheet work:** main reads [datasheet role and handoff](references/datasheet-agent.md); the researcher independently loads its reading and format references. Give absolute reference paths. Markdown links and parent context are not automatic instruction injection.
- **Create/update structured device knowledge or configure the library:** read [knowledge format](references/knowledge-format.md).
- **Prepare an unregistered PDF:** read [source preparation](references/source-preparation.md). Conversion is currently a URL-only helper script; registration is a project configuration edit, not an MCP tool.
- **Lay out or visually inspect a schematic:** read [layout](references/layout.md) and [realtime tool boundaries](references/realtime-tools.md).
- **Record, inspect, or revise design rationale:** read [view annotations](references/design-annotations.md).

## Reuse existing knowledge

Use `knowledge_search({query:"family or model keywords"})` for fuzzy candidate discovery; start broad and refine when useful. Verify manufacturer, exact orderable variant, package, and missing coverage. Use `knowledge_read({library_key})` for the complete index, then `knowledge_read({library_key, group_id, variant_id})` for relevant detail. Continue with the returned `next_cursor`; concatenate `text` pages before treating them as complete JSON.

Candidate matches and applicability metadata are not electrical proof. Reuse only entries whose scope and conditions fit the task; missing or inadequate knowledge requires source reading. A reuse-only task need not load all datasheet extraction guidance.

## Shared execution rules

- Use the actual tool schemas and returned identities. Do not invent document IDs, binding IDs, tool capabilities, successful calls, or saved state.
- For live edits, use protected `cicada_*` entries. Let runtime resolve targets, pin coordinates, snapshots, and write gates. Successful `next_context_token` can chain writes; full reread is needed at meaningful checkpoints or when state changes, not after every small step.
- Hook notifications are discovery hints. For schematic work, reread the actual view, selection, and annotations, then acknowledge that delivery only after incorporating it. Unknown is not empty or unchanged.
- A selection's whole-net projection helps explanation; it never expands edit/delete authorization.
- Do not bypass refusals with file tools, direct `.kicad_sch` edits, changed operation identities, forced saves, or target switching. Write protection is neither a human–AI mutex nor visual obstacle avoidance.
- Analysis/review/layout-only requests do not authorize drawing or persistent annotation writes. Keep human changes and unrelated designs intact.

Use the user's language for conversation unless requested otherwise. These English instructions do not require English research artifacts or search queries. Detailed user-facing documentation is indexed in [docs](../../../docs/README.md); schema files and current tool contracts remain authoritative for fields and capabilities.
