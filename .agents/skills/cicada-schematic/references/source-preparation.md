# Prepare and register source material

Use this when actual source material is missing or unregistered. A researcher with an existing document ID does not need to run conversion again. Source preparation requires appropriate task authority for cloud submission, artifact writes and project configuration changes; this guidance never grants those permissions.

The URL-only helper is [convert.py](../../../../tooling/mineru/convert.py), not an MCP tool. It needs the user's own MinerU **precise parsing API token** via `MINERU_API_TOKEN` or a local `--token-file`; do not inspect, print, hard-code, commit or transmit credentials outside the API request. Do not use the token-free lightweight API as an equivalent source format.

Follow the [source preparation and registration manual](../../../../docs/mineru-and-sources.md) for submit/poll/fetch and actual config examples. Do not submit paid tasks repeatedly to recover an uncertain outcome. Respect third-party processing rights; URL must be accessible to MinerU. No local-file upload is exposed by this helper.

Registration is a controlled edit of `.codex/datasheets.json`:

- Preserve existing `documents` and `pdf_renderer`; add one entry rather than replacing the catalog.
- Use a unique, stable `id` for the source/revision. This config field maps to the tool's `document_id`; it is not a device's exact variant ID.
- Set an evidence-based title. `package_dir` points to the actual extraction directory, which can be located through `zip-inventory.json`, not a guessed placeholder.
- Both `package_dir` and `source_pdf` must be existing project-relative paths with no absolute paths or `..`; resolving links outside the project is rejected.
- Verify the package contains exactly one `*_content_list_v2.json`, `layout.json` and relevant assets. The reader checks matching page counts; `full.md` alone is insufficient.
- Retain the original PDF separately for page rendering. This helper does not download the original PDF. Verify source/revision identity; do not silently substitute a newer/similar PDF. A verified original PDF bundled in the result can be used when available.
- After writing, verify `datasheet_search({})`, the document outline, and representative text/image/page reads. Page rendering needs `pdftoppm` or configured `pdf_renderer`. Do not declare registration/readability successful from file creation alone.

Catalog is reloaded on calls; no dedicated register tool or MCP restart is required. Source blocks remain scoped by both document and block ID. Registration does not create device knowledge, import a bundle, or promise complete parsing coverage.
