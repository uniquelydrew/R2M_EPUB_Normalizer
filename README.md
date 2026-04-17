# Read2Me EPUB Normalizer

Standalone EPUB normalization core and CLI for turning messy EPUB inputs into a
stable, minimally transformed, auditable canonical form for Read2Me ingestion.

```bash
read2me-epub-normalize input.epub -o normalized.epub --report report.json
read2me-epub-normalize input.epub --dry-run --report report.json
read2me-epub-normalize batch ./incoming ./normalized --report-dir ./reports
read2me-epub-normalize-gui
```

Python API:

```python
from pathlib import Path
from normalizer import NormalizerConfig, normalize_epub

result = normalize_epub(
    Path("input.epub"),
    Path("normalized.epub"),
    NormalizerConfig.permissive(report_path="report.json"),
)
```

The GUI opens a native file picker for one EPUB and a directory picker for the
output folder. It writes `<input>.normalized.epub` and
`<input>.normalization.json` into the selected output directory.

Design docs live in `docs/`:

- `architecture.md`
- `rules.md`
- `api.md`
- `report-schema.md`
- `report.schema.json`
- `implementation-plan.md`
- `regression-corpus.md`
