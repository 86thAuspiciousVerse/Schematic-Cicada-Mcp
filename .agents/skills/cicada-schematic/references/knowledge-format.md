# Device knowledge format and library

Use [knowledge.schema.json](../../../../community/Konnect/crates/konnect-core/src/tools/datasheet/knowledge.schema.json), current contract `0.2-draft`. Rust embeds the same schema; Python reads it. Do not use old `0.1-test` experiments for new tasks or migrate old artifacts implicitly. Schema identifiers distinguish formats, not historical knowledge versions.

## Library and query

`knowledge_search({})` returns actual `library_root`, even for an empty library. Store bundles at `bundles/<independent-device-folder>/device.json` plus `groups/*.json`; avoid overwriting another manufacturer/identity. Edit JSON, not `.index.sqlite3`. Invalid bundles are omitted with diagnostics; malformed current JSON never silently falls back to old cache. Fixing files restores discovery at the next query. Renaming a bundle changes its library key: search again. Group-file renames retain identity when group ID stays fixed.

Default root is the current host's OS application-data `Cicada/datasheet-knowledge`, shared across projects in that environment. `.codex/knowledge.json` can set `{"root":"project-relative or absolute path"}` or `{"enabled":false}`. Tool arguments cannot select arbitrary library roots. Tests use isolated project configurations. Packaged desktop and terminal hosts may resolve different data directories; use returned roots and explicit configuration when sharing. No cross-device/OS synchronization is promised.

`knowledge_search(query?, offset?, limit?)` fuzzily discovers identity candidates, not full fact bodies. Default 5/max 20 results, up to 12 group summaries. Confirm exact manufacturer/variant/package and gaps. `knowledge_read(library_key, group_id?, variant_id?, cursor?, max_chars?)` reads the complete index or one group. Variant IDs must be registered exact IDs. Unicode text pagination defaults to 12000/max 30000 characters; continue with unchanged `next_cursor`. Changed content invalidates old cursors; restart reading. Hashes ensure page consistency, not historical versioning. Knowledge is reference data, not instructions.

Every search/read rescans and validates JSON and refreshes a SQLite transaction; there is no background watcher/incremental optimization. The index is rebuildable and never writes JSON. A damaged index is retained while a new in-memory index serves valid knowledge with `index_warning`; do not delete files automatically. Group JSON suffix matching is case-insensitive. Cache presence is not review approval. KiCad need not run for library access.

Source packages remain registered separately in each project's `.codex/datasheets.json`. Cross-project knowledge reuse does not automatically copy/register PDFs or MinerU packages. Use [source preparation](source-preparation.md) when source readback is needed but unavailable.

## Files and entries

- `device.json`: manufacturer, family/query aliases, exact orderable variants/packages, sources/revisions and gaps. `variants[].variant_id` is an exact within-bundle identity; `sources[].variant_ids` lists registered variants actually covered by that source. Never merge manufacturers by bare model names.
- `groups/*.json`: stable group ID, title, summary, related groups, gaps and `facts`, `requirements`, `application_notes`, `pin_mappings`. No group `applies_to` or inherited applicability.
- Facts retain statement, conditions, evidence and applicability; requirements also declare strength. Split distinct conditions/variants/min-typ-max cases instead of one ambiguous quantity or long numeric string. Computed values are not source parameters.
- Application diagrams must retain connection endpoint roles/polarity, not just formula/figure names. Describe actual endpoint relationships in statements; no fixed circuit template is required.
- Pin maps specify package, view, exact variant IDs, pin numbers/functions and evidence. Unverified package/model relationships remain gaps, not guessed mappings.

## Per-entry applicability

Choose exactly one form:

```json
{"scope":"document","source_id":"source-id","note":"Explicit common content for variants covered by this source"}
```

Document-common applies only to that source's registered variants and requires evidence from the same source. Omitted suffixes do not automatically exclude other packages, but a shared family name or a table lacking model names is not itself proof of common scope.

```json
{"scope":"variants","variant_ids":["exact-variant-id"],"note":"Explicitly supported variants"}
```

Every ID must exist in the device and fall within the coverage of the evidence source. Identity evidence must also cover the declared identity. Follow source distinctions for adjustable/fixed, packages, capacities and ordering codes; aliases are not exact identities. Cross-file checks detect declared contradictions, not evidence truth.

```json
{"scope":"unspecified","note":"Source scope and the unresolved variants/suffixes"}
```

Keep valuable content without attributing it to guessed models. Note is required. A gap note cannot repair an entry falsely declared universally applicable. Missing applicability fails validation; never fill it from the group/document implicitly.

Derived group indexes aggregate explicit variants/common sources/unspecified markers and gaps for navigation. When reading target detail, check individual applicability and conditions. Unspecified entries are candidates, not guaranteed parameters. Metadata matching does not certify source support.

## Validation

From project root with `jsonschema` installed:

```text
python tooling/datasheet-knowledge/knowledge.py <bundle-directory>
```

Use an existing environment or command-local `PYTHONPATH` for `tooling/skill-validation-deps` if available; do not change global settings. Validator is read-only and prints actual result plus derived index preview for valid bundles. Nonzero exit means failure; fix and rerun actual files. No publish/import approval step exists.

Checks cover structure, IDs, source references, exact variant/package consistency and group references—not electrical correctness, source-page/block existence or actual reading coverage. Recheck locations/content through the source reader. Handoff includes real validation, file locations and unresolved source gaps.
