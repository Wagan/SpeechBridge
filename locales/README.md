# UI catalogs

Maintain hy.json, en.json and ru.json together in UTF-8. Use identical keys and named placeholders. Language names in the switcher always appear in their own language.

The Russian w.* entries are also the matching templates for existing worker console messages. Keep punctuation and placeholder positions aligned with the workers. Add a round-trip case when changing a template. Unknown diagnostics are displayed verbatim. Keep transcript headers, review annotations and SPEAKER_XX identifiers outside the translation layer.

Run the unit tests and the Windows GUI smoke test documented in [the stage report](../docs/STAGE_0_1_1_REPORT.md).
