# API and CLI Contract

## Python API

```python
from pathlib import Path
from normalizer import NormalizerConfig, normalize_epub

result = normalize_epub(
    Path("input.epub"),
    Path("normalized.epub"),
    NormalizerConfig.permissive(report_path="report.json"),
)
```

`NormalizationResult` includes `success`, `output_path`, `issues`, `actions`,
`file_summaries`, `fatal_errors`, and `statistics`.

## CLI

```bash
read2me-epub-normalize input.epub -o normalized.epub
read2me-epub-normalize input.epub -o normalized.epub --report report.json
read2me-epub-normalize input.epub -o normalized.epub --strict
read2me-epub-normalize input.epub -o normalized.epub --ocr-remediation
read2me-epub-normalize input.epub -o normalized.epub --no-ocr-remediation
read2me-epub-normalize input.epub --dry-run --report report.json
read2me-epub-normalize batch ./incoming ./normalized --report-dir ./reports
read2me-epub-normalize-gui
```

The first form is treated as `normalize input.epub`. `batch` processes top-level
`*.epub` files in lexical order.

The GUI is a thin Tkinter wrapper over the same Python API. It normalizes one
EPUB at a time and writes an auto-named JSON report beside the output EPUB.
