# EPUB Normalizer Architecture

## Product Shape

The normalizer is a standalone Python core library plus CLI. It has no Sigil,
Calibre, database, GUI, or editor runtime dependency. Future wrappers should call
the same `normalize_epub()` entrypoint instead of reimplementing rules.

## Layers

1. `container`: opens, extracts, resolves, and repackages EPUB OCF ZIPs.
2. `package`: parses OPF, manifest, spine, navigation hints, and package-level
   diagnostics.
3. `content`: parses spine XHTML/XML, applies conservative structural rewrites,
   validates references, and records content summaries.
4. `rules`: machine-readable rule taxonomy with category, severity, and
   fixability metadata.
5. `reporting`: issue/action/result models and JSON report emission.
6. `pipeline`: orchestration from intake through report/output.
7. `cli`: batch-friendly command contract over the core API.

## Determinism

Output packaging is sorted with `mimetype` first and uncompressed. Rules are
explicit and report actions by stable rule IDs. The MVP avoids widespread
renaming, CSS beautification, semantic prose rewriting, and segmentation.

## Repair Posture

Strict mode fails on structural errors. Permissive mode attempts low-risk parser
recovery and continues with warnings where possible. Ambiguous content defects
are surfaced as review-required issues rather than silently rewritten.
