# Read2Me EPUB Normalizer

Standalone EPUB normalization core and CLI for turning messy EPUB inputs into a
stable, minimally transformed, auditable canonical form for Read2Me ingestion.

## Requirements

- Python 3.11+
- `lxml` for XML/XHTML parsing
- `tkinter` for the optional native GUI, included with most Python installs

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -e . pytest build
```

## CLI Usage

```powershell
read2me-epub-normalize input.epub -o normalized.epub --report report.json
read2me-epub-normalize input.epub --dry-run --report report.json
read2me-epub-normalize batch ./incoming ./normalized --report-dir ./reports
```

OCR remediation is conservative and deterministic. It applies high-confidence
mechanical fixes in permissive mode and reports ambiguous artifacts for review:

```powershell
read2me-epub-normalize input.epub -o normalized.epub --ocr-remediation
read2me-epub-normalize input.epub -o normalized.epub --no-ocr-remediation
read2me-epub-normalize input.epub -o normalized.epub --ocr-language en
```

## GUI Usage

```powershell
read2me-epub-normalize-gui
```

The GUI opens a native file picker for one EPUB and a directory picker for the
output folder. It writes `<input>.normalized.epub` and
`<input>.normalization.json` into the selected output directory.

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

`NormalizationResult` includes success status, issues, actions, corrections,
file summaries, fatal errors, and statistics.

## Test and Build

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m compileall src tests
.\.venv\Scripts\python.exe -m build
```

The project uses a flattened `src` layout. Public imports should go through the
top-level facade:

```python
from normalizer import NormalizerConfig, normalize_epub
```

## Project Docs

Design docs live in `docs/`:

- `architecture.md`
- `rules.md`
- `api.md`
- `report-schema.md`
- `report.schema.json`
- `implementation-plan.md`
- `regression-corpus.md`
