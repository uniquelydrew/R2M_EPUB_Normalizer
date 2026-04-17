# Rule Taxonomy

The machine-usable source of truth is `rules.taxonomy`.

| Category | Examples | MVP behavior |
| --- | --- | --- |
| Container | `OCF-001`, `OCF-002`, `OCF-003` | Verify ZIP/container, resolve OPF, write canonical EPUB ZIP shape. |
| Package | `OPF-001`..`OPF-004` | Parse OPF, verify manifest/spine, report missing nav/NCX. |
| Markup | `XHTML-001`..`XHTML-003` | Parse content docs, recover in permissive mode, remove safe wrapper noise. |
| Cleanup | `TEXT-001`..`TEXT-003` | Normalize low-risk whitespace, detect duplicates and OCR-like artifacts. |
| OCR remediation | `OCR-001`..`OCR-005` | Apply deterministic English-safe OCR fixes in permissive mode; report ambiguous artifacts for review. |
| Resources | `RES-001` | Report unresolved internal href/src references. |
| Read2Me | `R2M-001` | Record paragraph/text statistics for downstream ingestion heuristics. |

Severities are `info`, `warning`, `error`, and `fatal`. Fix risks are
`lossless`, `low_risk`, and `review_required`.
