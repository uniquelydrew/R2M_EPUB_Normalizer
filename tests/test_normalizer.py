from __future__ import annotations

import json
import zipfile
from pathlib import Path

from cli import main
from normalizer import NormalizerConfig, normalize_epub
from ui import can_normalize, config_for_report, output_paths_for


def write_epub(path: Path, duplicate: bool = False, malformed: bool = False, extra_text: str = "", language: str = "en") -> None:
    body_text = " ".join(["This is a long chapter body used for duplicate detection."] * 20)
    chapter_1 = f"""<?xml version="1.0" encoding="utf-8"?>
<html xmlns="http://www.w3.org/1999/xhtml"><head><title>One</title></head>
<body><div></div><h1>Chapter One</h1><p> Hello   <span>world</span>. {extra_text}</p><p><code>bad , code</code></p><p>{body_text}</p></body></html>"""
    chapter_2 = chapter_1 if duplicate else chapter_1.replace("Chapter One", "Chapter Two").replace("world", "reader")
    if malformed:
        chapter_2 = "<html><body><p>Broken <b>markup</p></body></html>"

    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        archive.writestr(
            "META-INF/container.xml",
            """<?xml version="1.0"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles>
</container>""",
        )
        archive.writestr(
            "OEBPS/content.opf",
            f"""<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="bookid">test</dc:identifier><dc:title>Test</dc:title><dc:language>{language}</dc:language></metadata>
  <manifest>
    <item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>
    <item id="c1" href="chapter1.xhtml" media-type="application/xhtml+xml"/>
    <item id="c2" href="chapter2.xhtml" media-type="application/xhtml+xml"/>
  </manifest>
  <spine><itemref idref="c1"/><itemref idref="c2"/></spine>
</package>""",
        )
        archive.writestr("OEBPS/nav.xhtml", """<html xmlns="http://www.w3.org/1999/xhtml"><body><nav epub:type="toc" xmlns:epub="http://www.idpf.org/2007/ops"><ol><li><a href="chapter1.xhtml">One</a></li></ol></nav></body></html>""")
        archive.writestr("OEBPS/chapter1.xhtml", chapter_1)
        archive.writestr("OEBPS/chapter2.xhtml", chapter_2)


def test_normalize_epub_writes_output_and_report(tmp_path: Path) -> None:
    source = tmp_path / "source.epub"
    output = tmp_path / "normalized.epub"
    report = tmp_path / "report.json"
    write_epub(source)

    result = normalize_epub(source, output, NormalizerConfig.permissive(report_path=str(report)))

    assert result.success
    assert output.exists()
    assert report.exists()
    with zipfile.ZipFile(output) as archive:
        assert archive.namelist()[0] == "mimetype"
        rewritten = archive.read("OEBPS/chapter1.xhtml").decode("utf-8")
    assert "<span>" not in rewritten
    report_data = json.loads(report.read_text(encoding="utf-8"))
    assert report_data["statistics"]["manifest_items"] == 3


def test_duplicate_chapter_detection_is_review_required(tmp_path: Path) -> None:
    source = tmp_path / "duplicate.epub"
    output = tmp_path / "normalized.epub"
    write_epub(source, duplicate=True)

    result = normalize_epub(source, output, NormalizerConfig.permissive())

    duplicate_issues = [issue for issue in result.issues if issue.rule_id == "TEXT-002"]
    assert duplicate_issues
    assert duplicate_issues[0].review_required


def test_strict_mode_fails_malformed_xhtml(tmp_path: Path) -> None:
    source = tmp_path / "broken.epub"
    output = tmp_path / "normalized.epub"
    write_epub(source, malformed=True)

    result = normalize_epub(source, output, NormalizerConfig.strict())

    assert not result.success
    assert any(issue.rule_id == "XHTML-001" for issue in result.issues)


def test_cli_default_single_command(tmp_path: Path) -> None:
    source = tmp_path / "source.epub"
    output = tmp_path / "normalized.epub"
    write_epub(source)

    assert main([str(source), "-o", str(output)]) == 0
    assert output.exists()


def test_ocr_remediation_applies_deterministic_fixes_in_permissive_mode(tmp_path: Path) -> None:
    source = tmp_path / "ocr.epub"
    output = tmp_path / "normalized.epub"
    write_epub(source, extra_text="A \ufb01le with soft\u00adhyphen , and don ' t panic.")

    result = normalize_epub(source, output, NormalizerConfig.permissive())

    assert result.success
    assert {correction.rule_id for correction in result.corrections} >= {"OCR-001", "OCR-002", "OCR-003", "OCR-004"}
    assert all(correction.applied for correction in result.corrections)
    with zipfile.ZipFile(output) as archive:
        rewritten = archive.read("OEBPS/chapter1.xhtml").decode("utf-8")
    assert "file with softhyphen, and don't panic" in rewritten
    assert "bad , code" in rewritten


def test_ocr_remediation_reports_only_in_strict_and_dry_run(tmp_path: Path) -> None:
    source = tmp_path / "strict-ocr.epub"
    output = tmp_path / "normalized.epub"
    write_epub(source, extra_text="A \ufb01le , here.")

    strict_result = normalize_epub(source, output, NormalizerConfig.strict())
    dry_result = normalize_epub(source, output, NormalizerConfig.permissive(dry_run=True))

    assert strict_result.success
    assert strict_result.corrections
    assert not any(correction.applied for correction in strict_result.corrections)
    assert dry_result.success
    assert dry_result.corrections
    assert not any(correction.applied for correction in dry_result.corrections)


def test_english_specific_ocr_rule_skips_non_english_metadata(tmp_path: Path) -> None:
    source = tmp_path / "non-english.epub"
    output = tmp_path / "normalized.epub"
    write_epub(source, extra_text="don ' t", language="fr")

    result = normalize_epub(source, output, NormalizerConfig.permissive())

    assert not any(correction.rule_id == "OCR-004" for correction in result.corrections)
    with zipfile.ZipFile(output) as archive:
        rewritten = archive.read("OEBPS/chapter1.xhtml").decode("utf-8")
    assert "don ' t" in rewritten


def test_ocr_artifact_detection_is_review_only(tmp_path: Path) -> None:
    source = tmp_path / "artifact.epub"
    output = tmp_path / "normalized.epub"
    write_epub(source, extra_text="Scanned by Example Crew.")

    result = normalize_epub(source, output, NormalizerConfig.permissive())

    artifact_issues = [issue for issue in result.issues if issue.rule_id == "OCR-005"]
    assert artifact_issues
    assert artifact_issues[0].review_required


def test_ui_helpers_generate_auto_named_outputs(tmp_path: Path) -> None:
    input_path = tmp_path / "Book.epub"
    output_dir = tmp_path / "out"
    output_epub, report = output_paths_for(input_path, output_dir)

    assert output_epub == output_dir / "Book.normalized.epub"
    assert report == output_dir / "Book.normalization.json"
    assert can_normalize(str(input_path), str(output_dir))
    assert not can_normalize("", str(output_dir))
    assert config_for_report(report).report_path == str(report)
