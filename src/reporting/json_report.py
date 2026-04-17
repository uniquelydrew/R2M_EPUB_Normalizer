from __future__ import annotations

import json
from pathlib import Path

from .models import NormalizationResult


def write_json_report(result: NormalizationResult, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result.to_dict(), indent=2, sort_keys=True), encoding="utf-8")
