from __future__ import annotations

import hashlib
import re
from pathlib import Path
from urllib.parse import unquote, urldefrag

from lxml import etree, html

from config import NormalizerConfig
from package.opf import PackageInfo
from reporting.models import Action, ActionRisk, Correction, FileSummary, Issue, NormalizationResult, Severity

XHTML_MEDIA_TYPES = {"application/xhtml+xml", "text/html"}
EMPTY_WRAPPER_TAGS = {"div", "section", "article", "span"}
OCR_PATTERNS = (
    re.compile(r"\b(?:scanned by|proofed by|ocr by)\b", re.IGNORECASE),
    re.compile(r"\b(?:visit|downloaded from)\s+(?:www\.|https?://)", re.IGNORECASE),
    re.compile(r"[A-Za-z]+-\s+[a-z]{2,}"),
)
PRESERVE_TEXT_TAGS = {"pre", "code", "script", "style", "math", "svg"}
LIGATURES = {
    "\ufb00": "ff",
    "\ufb01": "fi",
    "\ufb02": "fl",
    "\ufb03": "ffi",
    "\ufb04": "ffl",
}
ENGLISH_CONTRACTION_RE = re.compile(r"\b([A-Za-z]+)\s+'\s+(t|re|ve|ll|d|m|s)\b")


def is_content_doc(media_type: str) -> bool:
    return media_type in XHTML_MEDIA_TYPES or (media_type.endswith("+xml") and "html" in media_type)


def normalize_content_documents(package: PackageInfo, config: NormalizerConfig, result: NormalizationResult) -> None:
    signatures: dict[str, str] = {}
    for item in package.spine_content_items():
        if is_content_doc(item.media_type):
            normalize_xhtml_file(package.resolve_href(item.href), item.media_type, package, config, result, signatures)


def normalize_xhtml_file(path: Path, media_type: str, package: PackageInfo, config: NormalizerConfig, result: NormalizationResult, signatures: dict[str, str]) -> None:
    summary = result.file_summaries.setdefault(str(path), FileSummary(str(path), media_type))
    if not path.exists():
        return
    parser = etree.XMLParser(resolve_entities=False, recover=not config.is_strict(), remove_blank_text=False)
    source = path.read_bytes()
    try:
        root = etree.fromstring(source, parser)
    except etree.XMLSyntaxError as exc:
        if config.is_strict():
            result.add_issue(Issue(f"issue-xhtml-001-{path.name}", "XHTML-001", Severity.ERROR, f"Content document is not well-formed XML: {exc}.", str(path), review_required=True))
            return
        try:
            root = html.fromstring(source)
            result.add_issue(Issue(f"issue-xhtml-001-recovered-{path.name}", "XHTML-001", Severity.WARNING, "Recovered malformed content document with HTML parser.", str(path), evidence=str(exc)[:300], auto_fixed=True))
        except etree.ParserError as html_exc:
            result.add_issue(Issue(f"issue-xhtml-001-unrecoverable-{path.name}", "XHTML-001", Severity.ERROR, f"Content document could not be recovered: {html_exc}.", str(path), review_required=True))
            return

    changed = False
    if config.cleanup_whitespace:
        changed |= normalize_whitespace(root, path, result)
    if config.simplify_wrappers:
        changed |= simplify_wrappers(root, path, result)
    changed |= remediate_ocr_text(root, path, package, config, result)
    inspect_resource_references(root, path, result)
    detect_ocr_artifacts(root, path, result)

    text = visible_text(root)
    summary.text_chars = len(text)
    summary.paragraphs = len(root.xpath("//*[local-name()='p']"))
    if config.detect_duplicates:
        detect_duplicate_signature(path, text, signatures, result)

    if changed and not config.dry_run:
        path.write_bytes(etree.tostring(root, encoding="utf-8", xml_declaration=True, pretty_print=config.pretty_print_xhtml))


def normalize_whitespace(root: etree._Element, path: Path, result: NormalizationResult) -> bool:
    changed = False
    for node in root.iter():
        for attr in ("text", "tail"):
            value = getattr(node, attr)
            if value:
                normalized = re.sub(r"[ \t\r\f\v]+", " ", value)
                normalized = re.sub(r"\n{3,}", "\n\n", normalized)
                if normalized != value:
                    setattr(node, attr, normalized)
                    changed = True
    if changed:
        result.add_action(Action(f"action-text-001-{path.name}", "TEXT-001", "Normalized conservative whitespace in text nodes.", str(path), ActionRisk.LOW_RISK))
    return changed


def simplify_wrappers(root: etree._Element, path: Path, result: NormalizationResult) -> bool:
    changed = False
    for node in list(root.iter()):
        local = etree.QName(node).localname.lower() if isinstance(node.tag, str) else ""
        if local == "span" and not node.attrib:
            unwrap(node)
            changed = True
        elif local in EMPTY_WRAPPER_TAGS and not node.attrib and not (node.text or "").strip() and len(node) == 0:
            parent = node.getparent()
            if parent is not None:
                parent.remove(node)
                changed = True
    if changed:
        result.add_action(Action(f"action-xhtml-002-{path.name}", "XHTML-002", "Removed empty wrappers and unwrapped attribute-free spans.", str(path), ActionRisk.LOSSLESS))
    return changed


def unwrap(node: etree._Element) -> None:
    parent = node.getparent()
    if parent is None:
        return
    index = parent.index(node)
    if node.text:
        if index == 0:
            parent.text = (parent.text or "") + node.text
        else:
            previous = parent[index - 1]
            previous.tail = (previous.tail or "") + node.text
    for child in list(node):
        node.remove(child)
        parent.insert(index, child)
        index += 1
    if node.tail:
        if index == 0:
            parent.text = (parent.text or "") + node.tail
        else:
            previous = parent[index - 1]
            previous.tail = (previous.tail or "") + node.tail
    parent.remove(node)


def inspect_resource_references(root: etree._Element, path: Path, result: NormalizationResult) -> None:
    for attr in ("href", "src"):
        for node in root.xpath(f"//*[@{attr}]"):
            value = node.get(attr)
            if not value or value.startswith(("http://", "https://", "mailto:", "#", "data:")):
                continue
            raw, _fragment = urldefrag(value)
            if raw and not (path.parent / unquote(raw)).resolve().exists():
                issue_hash = hashlib.sha1((str(path) + value).encode()).hexdigest()[:10]
                result.add_issue(Issue(f"issue-res-001-{issue_hash}", "RES-001", Severity.WARNING, f"Internal reference does not resolve: {value}.", str(path), evidence=etree.QName(node).localname, review_required=True))


def remediate_ocr_text(root: etree._Element, path: Path, package: PackageInfo, config: NormalizerConfig, result: NormalizationResult) -> bool:
    language = (config.ocr_language or package.language or "").lower()
    english = not language or language.startswith("en")
    apply_changes = config.should_apply_ocr_remediation() and not config.dry_run
    changed = False
    applied_by_rule: set[str] = set()
    for node in root.iter():
        if should_preserve_text(node):
            continue
        for attr in ("text", "tail"):
            value = getattr(node, attr)
            if not value:
                continue
            new_value, corrections = correct_ocr_value(value, english)
            if not corrections:
                continue
            if apply_changes and new_value != value:
                setattr(node, attr, new_value)
                changed = True
            for correction in corrections:
                correction_id = stable_correction_id(path, correction["rule_id"], value, correction["before"], correction["after"], attr)
                applied = apply_changes and correction["before"] != correction["after"]
                result.add_correction(
                    Correction(
                        correction_id,
                        correction["rule_id"],
                        str(path),
                        correction["before"],
                        correction["after"],
                        correction["confidence"],
                        applied,
                        False,
                        correction["reason"],
                        context=attr,
                    )
                )
                if applied:
                    applied_by_rule.add(correction["rule_id"])
                else:
                    result.add_issue(
                        Issue(
                            f"issue-{correction_id}",
                            correction["rule_id"],
                            Severity.INFO,
                            f"OCR correction identified but not applied: {correction['reason']}.",
                            str(path),
                            logical_location=attr,
                            evidence=correction["before"][:160],
                            auto_fixed=False,
                        )
                    )
    for rule_id in sorted(applied_by_rule):
        result.add_action(Action(f"action-{rule_id.lower()}-{path.name}", rule_id, "Applied deterministic OCR text corrections.", str(path), ActionRisk.LOW_RISK))
    return changed


def correct_ocr_value(value: str, english: bool) -> tuple[str, list[dict[str, object]]]:
    corrections: list[dict[str, object]] = []
    current = value
    for ligature, replacement in LIGATURES.items():
        if ligature in current:
            before = current
            current = current.replace(ligature, replacement)
            corrections.append(make_correction("OCR-001", before, current, 1.0, "Normalized Unicode OCR ligature."))
    if "\u00ad" in current:
        before = current
        current = current.replace("\u00ad", "")
        corrections.append(make_correction("OCR-002", before, current, 1.0, "Removed soft hyphen character."))
    before = current
    current = re.sub(r"\s+([,.;:!?])", r"\1", current)
    current = re.sub(r"([({\[])\s+", r"\1", current)
    current = re.sub(r"\s+([)}\]])", r"\1", current)
    if current != before:
        corrections.append(make_correction("OCR-003", before, current, 0.98, "Corrected objective punctuation spacing."))
    if english:
        before = current
        current = ENGLISH_CONTRACTION_RE.sub(r"\1'\2", current)
        if current != before:
            corrections.append(make_correction("OCR-004", before, current, 0.96, "Corrected unambiguous English contraction spacing."))
    return current, corrections


def make_correction(rule_id: str, before: str, after: str, confidence: float, reason: str) -> dict[str, object]:
    return {
        "rule_id": rule_id,
        "before": before[:240],
        "after": after[:240],
        "confidence": confidence,
        "reason": reason,
    }


def should_preserve_text(node: etree._Element) -> bool:
    for ancestor in (node, *node.iterancestors()):
        if isinstance(ancestor.tag, str) and etree.QName(ancestor).localname.lower() in PRESERVE_TEXT_TAGS:
            return True
    return False


def stable_correction_id(path: Path, rule_id: str, value: str, before: object, after: object, attr: str) -> str:
    digest = hashlib.sha1(f"{path}|{rule_id}|{value}|{before}|{after}|{attr}".encode("utf-8")).hexdigest()[:12]
    return f"correction-{rule_id.lower()}-{digest}"


def detect_ocr_artifacts(root: etree._Element, path: Path, result: NormalizationResult) -> None:
    text = visible_text(root)
    for pattern in OCR_PATTERNS:
        match = pattern.search(text)
        if match:
            pattern_id = hashlib.sha1(pattern.pattern.encode("utf-8")).hexdigest()[:8]
            result.add_issue(Issue(f"issue-ocr-005-{path.name}-{pattern_id}", "OCR-005", Severity.WARNING, "Possible OCR/publisher artifact detected for review.", str(path), evidence=match.group(0)[:160], review_required=True))
            break


def detect_duplicate_signature(path: Path, text: str, signatures: dict[str, str], result: NormalizationResult) -> None:
    normalized = re.sub(r"\W+", " ", text.lower()).strip()
    if len(normalized) < 400:
        return
    digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
    if digest in signatures:
        result.add_issue(Issue(f"issue-text-002-{path.name}", "TEXT-002", Severity.WARNING, "Possible duplicate spine document content detected.", str(path), evidence=f"Matches {signatures[digest]}", review_required=True))
    else:
        signatures[digest] = str(path)


def visible_text(root: etree._Element) -> str:
    return " ".join(part.strip() for part in root.itertext() if part and part.strip())
