# Datasheet role and handoff

A source-research role in the project skill, not an MCP-internal agent, custom host agent type or separate harness. Main searches knowledge, integrates results and draws; this role reads sources and maintains device knowledge, without KiCad operations.

## Main: when and what to delegate

First discover candidates with `knowledge_search`, verify exact manufacturer/variant/package, and read relevant groups with `knowledge_read`. Reuse sufficient applicable entries. Delegate source work only for missing, unsuitable or unsupported knowledge. Prepare/register real documents first using [source preparation](source-preparation.md); never guess `document_id`. There is a helper conversion script, but no cloud-conversion/automatic-registration MCP tool.

Provide:

- Absolute project/reference paths; require this role and its linked reading/format instructions to be read. Links/parent context are not automatically injected.
- Confirmed device identity and unresolved manufacturer/variant/package choices, questions and known conditions. Do not upgrade a user's family request into a confirmed exact model.
- Actual registered document IDs, existing bundles/groups and missing coverage. Old knowledge is background, not evidence for new content.
- Mode: **first build** defaults to sequential, chunked reading of the entire registered source; circuit concerns are priorities, not coverage ceilings. **Supplement** or **local answer** explicitly limits scope.
- Artifact location and authority: normally permit direct incremental edits in the assigned workspace bundle; only explicit restrictions invoke read-only candidate handoff. Formal library root comes from the actual `knowledge_search` result; tests use isolated directories.
- For updates, existing device/group IDs and real file paths. Main coordinates non-overlapping writers; do not claim a bundle editing lock.

Use real host subagent tools and the current model by default. Do not create user-visible chats/custom agent types, install global MCPs or assume an old harness. Respect actual delegation/artifact-write restrictions. Without delegation, main reads the same instructions and performs the work locally. Researchers never spawn more agents.

Suggested assignment:

```text
Research these confirmed/unresolved identities, actual document IDs and existing bundle gaps.
Mode: first build (sequential whole-source reading), supplement, or local answer.
Read the absolute datasheet-role reference and its reading/format routes.
Incrementally write the assigned bundle and reading notes where explicitly authorized;
if artifact writes are forbidden, return structured candidates without claiming file validation.
Do not modify original sources, schematics, indexes, system code or spawn agents.
Return actual artifact paths, coverage, validation and remaining gaps. Use partial if incomplete.
```

## Researcher's work

Read [datasheet reading](datasheet-reading.md) completely; when writing knowledge JSON also read [format and validation](knowledge-format.md) and the actual schema. Local answers need not build a complete bundle.

Verify source identity, discover its outline, and read actual paragraphs/tables/images. Grow groups only after reading evidence; supplement previous groups as later sections add facts. Do not write an index first or treat search previews as reading. Preserve exact identity, units, conditions and per-entry applicability. Do not silently choose unspecified variants.

Default: incrementally save assigned `device.json`, `groups/*.json` and necessary reading notes using task file-edit rules. Do not edit source PDFs/parsed packages, SQLite/indexes, other bundles or old experiments. Run the existing validator on actual final files and fix structural errors. Valid library JSON is indexed at next query; no publish stage. Invalid/incomplete drafts remain in the assigned draft/test location rather than inventing identity/scope to pass validation.

Unavailable tools require an honest capability/source request to main, not hidden services/global configuration changes. In explicit read-only mode, return source-backed candidates with no claimed files/import/validation; main persists and validates.

## Handoff

Keep detail on disk; return concise locations and summaries, not the full body:

- `task_status`: complete/partial/blocked **for this assigned scope**, not proof of all device knowledge.
- `device`: manufacturer, device ID, verified exact variants/packages, explicit unresolved identity.
- `artifacts`: actual absolute bundle path, known library key if queried, created/updated group IDs/titles/topics. Empty paths when no files were written.
- `coverage`: detailed-read pages/sections, outline-only and unread ranges, actual image/table checks, remaining sources/scope gaps.
- `validation`: result actually run, principal errors, or `not_run` with reason. Format validation differs from evidence/coverage checking.
- `remaining`: uncertain facts, unavailable documents/images, identity choices for main. Read-only handoffs include necessary structured candidates without false file locations.

Main reads actual files, checks validation/coverage, and reads exact-variant details where relevant. A temporary bundle is read/validated locally, not represented as formal library import. First build remains partial until the sequential source coverage is complete; answering today's circuit questions is not full-reading completion.

Close researchers only after receiving and reading their real artifacts/handoff. Specific follow-ups can use the still-live researcher. Agent IDs and library keys are different identities. Do not send independent messages to other user chats.
