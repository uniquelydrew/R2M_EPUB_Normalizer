from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from config import NormalizerConfig
from container.epub import EpubWorkspace, extract_epub, resolve_package_path, write_epub
from content.xhtml import normalize_content_documents
from package.opf import parse_opf
from reporting.json_report import write_json_report
from reporting.models import Issue, NormalizationResult, Severity
from rules.taxonomy import rules_as_dicts


def normalize_epub(input_path: Path, output_path: Path | None, config: NormalizerConfig | None = None) -> NormalizationResult:
    config = config or NormalizerConfig()
    input_path = Path(input_path)
    output_path = Path(output_path) if output_path else None
    result = NormalizationResult(False, input_path, None if config.dry_run else output_path, config.mode.value)
    result.statistics["config"] = config.to_dict()
    result.statistics["rule_taxonomy"] = rules_as_dicts()

    debug_dir = Path(config.extract_debug_dir) if config.extract_debug_dir else None
    try:
        with EpubWorkspace(input_path, keep_dir=debug_dir) as workspace:
            assert workspace.root is not None
            if not input_path.exists():
                result.add_issue(Issue("issue-input-missing", "OCF-001", Severity.FATAL, f"Input path does not exist: {input_path}."))
                return _finish(result, config)
            if not extract_epub(input_path, workspace.root, result):
                return _finish(result, config)
            opf_path = resolve_package_path(workspace.root, result)
            if opf_path is None:
                return _finish(result, config)
            package = parse_opf(opf_path, result)
            if package is None:
                return _finish(result, config)
            normalize_content_documents(package, config, result)
            if config.is_strict() and any(issue.severity in {Severity.ERROR, Severity.FATAL} for issue in result.issues):
                return _finish(result, config)
            if not config.dry_run:
                if output_path is None:
                    result.add_issue(Issue("issue-output-missing", "OCF-003", Severity.FATAL, "Output path is required unless dry_run is enabled."))
                    return _finish(result, config)
                write_epub(workspace.root, output_path, result)
                result.output_path = output_path
            elif debug_dir is None:
                result.statistics["dry_run_note"] = "Temporary extraction discarded after inspection."
            if debug_dir and config.dry_run:
                result.statistics["debug_extraction"] = str(debug_dir)
    except Exception as exc:
        result.add_issue(Issue("issue-pipeline-unhandled", "PIPELINE", Severity.FATAL, f"Unhandled normalization failure: {exc!r}."))
    return _finish(result, config)


def normalize_batch(input_dir: Path, output_dir: Path, report_dir: Path | None, config: NormalizerConfig) -> list[NormalizationResult]:
    input_dir = Path(input_dir)
    output_dir = Path(output_dir)
    results: list[NormalizationResult] = []
    for input_path in sorted(input_dir.glob("*.epub")):
        item_config = replace(config)
        if report_dir:
            item_config.report_path = str(Path(report_dir) / f"{input_path.stem}.normalization.json")
        results.append(normalize_epub(input_path, output_dir / input_path.name, item_config))
    return results


def _finish(result: NormalizationResult, config: NormalizerConfig) -> NormalizationResult:
    has_fatal = any(issue.severity == Severity.FATAL for issue in result.issues)
    has_error = any(issue.severity == Severity.ERROR for issue in result.issues)
    success = not has_fatal and not (config.is_strict() and has_error)
    if not config.dry_run and result.output_path:
        success = success and result.output_path.exists()
    result.finish(success)
    if config.report_path:
        write_json_report(result, Path(config.report_path))
    return result
