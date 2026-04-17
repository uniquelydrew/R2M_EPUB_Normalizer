from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from config import ExecutionMode, NormalizerConfig
from pipeline.normalizer import normalize_batch, normalize_epub


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="read2me-epub-normalize", description="Normalize EPUBs for Read2Me ingestion.")
    subparsers = parser.add_subparsers(dest="command")

    single = subparsers.add_parser("normalize", help="Normalize one EPUB.")
    add_common_flags(single)
    single.add_argument("input", type=Path)
    single.add_argument("-o", "--output", type=Path)

    batch = subparsers.add_parser("batch", help="Normalize all .epub files in a directory.")
    add_common_flags(batch)
    batch.add_argument("input_dir", type=Path)
    batch.add_argument("output_dir", type=Path)
    batch.add_argument("--report-dir", type=Path)

    return parser


def add_common_flags(parser: argparse.ArgumentParser) -> None:
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--strict", action="store_true", help="Fail on structural errors and unsafe rewrites.")
    mode.add_argument("--permissive", action="store_true", help="Attempt safe recovery where possible.")
    parser.add_argument("--report", type=Path, help="Write JSON normalization report.")
    parser.add_argument("--dry-run", action="store_true", help="Inspect and report without writing an EPUB.")
    parser.add_argument("--extract-debug", type=Path, help="Keep extracted working files in this directory.")
    parser.add_argument("--pretty-xhtml", action="store_true", help="Pretty-print rewritten XHTML.")
    ocr = parser.add_mutually_exclusive_group()
    ocr.add_argument("--ocr-remediation", action="store_true", help="Apply deterministic OCR remediation when safe.")
    ocr.add_argument("--no-ocr-remediation", action="store_true", help="Disable OCR remediation and report detections only.")
    parser.add_argument("--ocr-language", help="Override OPF language for language-specific OCR rules, for example en.")


def config_from_args(args: argparse.Namespace) -> NormalizerConfig:
    mode = ExecutionMode.STRICT if getattr(args, "strict", False) else ExecutionMode.PERMISSIVE
    return NormalizerConfig(
        mode=mode,
        dry_run=getattr(args, "dry_run", False),
        extract_debug_dir=str(args.extract_debug) if getattr(args, "extract_debug", None) else None,
        report_path=str(args.report) if getattr(args, "report", None) else None,
        pretty_print_xhtml=getattr(args, "pretty_xhtml", False),
        ocr_remediation=ocr_remediation_from_args(args),
        ocr_language=getattr(args, "ocr_language", None),
    )


def ocr_remediation_from_args(args: argparse.Namespace) -> bool | None:
    if getattr(args, "ocr_remediation", False):
        return True
    if getattr(args, "no_ocr_remediation", False):
        return False
    return None


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] not in {"normalize", "batch", "-h", "--help"}:
        argv = ["normalize", *argv]
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "batch":
        results = normalize_batch(args.input_dir, args.output_dir, args.report_dir, config_from_args(args))
        print(json.dumps({"processed": len(results), "succeeded": sum(result.success for result in results)}, indent=2))
        return 0 if all(result.success for result in results) else 1
    if not getattr(args, "input", None):
        parser.error("input EPUB is required")
    result = normalize_epub(args.input, args.output, config_from_args(args))
    print(json.dumps({"success": result.success, "issues": result.issue_counts_by_severity(), "output": str(result.output_path) if result.output_path else None}, indent=2))
    return 0 if result.success else 1


if __name__ == "__main__":
    raise SystemExit(main())
