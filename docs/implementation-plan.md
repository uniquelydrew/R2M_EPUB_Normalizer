# MVP Implementation Plan

1. Container/package discovery: open ZIP, extract, resolve `container.xml`, and
   parse OPF. Validation: fatal reports for unreadable containers and missing
   OPF.
2. XHTML parse/rewrite pipeline: parse spine documents with strict/permissive
   behavior. Validation: malformed XML fails strict and attempts recovery in
   permissive.
3. Structural rules: normalize whitespace and remove safe wrapper noise.
   Validation: changed files are logged as actions.
4. Duplicate detection: signature spine text after conservative normalization.
   Validation: repeated long chapter bodies produce review-required warnings.
5. Artifact heuristics: flag OCR/publisher strings without modifying prose.
   Validation: evidence snippets appear in the report.
6. Repackage: write `mimetype` first, then sorted deflated files. Validation:
   output EPUB exists and can be reopened as ZIP.
7. CLI and batch mode: expose single and batch workflows. Validation: commands
   return nonzero on failed normalization.
8. Studio hooks: keep config/result serializable and avoid adapter-specific
   runtime assumptions.
