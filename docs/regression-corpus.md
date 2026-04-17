# Regression Corpus Strategy

Build a fixture corpus with small synthetic EPUBs plus permission-cleared real
samples. Keep each case minimal and label the defect it exercises.

Recommended buckets:

1. Clean EPUB 3 baseline with nav and two spine docs.
2. Missing `container.xml`, bad OPF path, unreadable ZIP.
3. OPF manifest href missing from archive.
4. Spine itemref pointing at a nonexistent manifest ID.
5. Malformed XHTML recoverable by permissive mode.
6. Duplicate chapter body in two spine documents.
7. Wrapper-heavy markup with empty div/span soup.
8. Broken image/src and anchor references.
9. OCR/publisher artifact text such as scanner credits or source watermarks.
10. EPUB with no nav but with NCX, and EPUB with neither nav nor NCX.

Each fixture should assert report issue IDs, action IDs, output ZIP shape, and
whether strict/permissive mode should succeed.
