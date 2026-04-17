from __future__ import annotations

from dataclasses import asdict, dataclass

from reporting.models import ActionRisk, Severity


@dataclass(frozen=True, slots=True)
class RuleDefinition:
    rule_id: str
    category: str
    description: str
    enabled_by_default: bool
    severity: Severity
    auto_fix: bool
    fix_risk: ActionRisk | None

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["severity"] = self.severity.value
        data["fix_risk"] = self.fix_risk.value if self.fix_risk else None
        return data


RULES: tuple[RuleDefinition, ...] = (
    RuleDefinition("OCF-001", "container", "EPUB must be a readable ZIP archive.", True, Severity.FATAL, False, None),
    RuleDefinition("OCF-002", "container", "META-INF/container.xml must resolve an OPF package document.", True, Severity.FATAL, False, None),
    RuleDefinition("OCF-003", "container", "Output EPUB must place uncompressed mimetype first.", True, Severity.ERROR, True, ActionRisk.LOSSLESS),
    RuleDefinition("OPF-001", "package", "OPF package document must parse as XML.", True, Severity.FATAL, False, None),
    RuleDefinition("OPF-002", "package", "Manifest hrefs should resolve to files in the container.", True, Severity.ERROR, False, None),
    RuleDefinition("OPF-003", "package", "Spine itemrefs should resolve to manifest items.", True, Severity.ERROR, False, None),
    RuleDefinition("OPF-004", "package", "Navigation document should be present or explicitly reported missing.", True, Severity.WARNING, False, None),
    RuleDefinition("XHTML-001", "markup", "Spine content documents should parse into XHTML/XML trees.", True, Severity.ERROR, True, ActionRisk.LOW_RISK),
    RuleDefinition("XHTML-002", "markup", "Empty non-semantic wrappers may be removed.", True, Severity.INFO, True, ActionRisk.LOSSLESS),
    RuleDefinition("XHTML-003", "markup", "Excessive span wrappers without attributes may be unwrapped.", True, Severity.INFO, True, ActionRisk.LOSSLESS),
    RuleDefinition("TEXT-001", "content_cleanup", "Whitespace should be normalized conservatively inside text nodes.", True, Severity.INFO, True, ActionRisk.LOW_RISK),
    RuleDefinition("TEXT-002", "content_cleanup", "Duplicate chapter/body signatures should be detected.", True, Severity.WARNING, False, None),
    RuleDefinition("TEXT-003", "content_cleanup", "Common OCR or publisher artifacts should be surfaced for review.", True, Severity.WARNING, False, None),
    RuleDefinition("OCR-001", "ocr_remediation", "Unicode OCR ligatures should be normalized to plain letter sequences.", True, Severity.INFO, True, ActionRisk.LOSSLESS),
    RuleDefinition("OCR-002", "ocr_remediation", "Soft hyphen characters should be removed from text nodes.", True, Severity.INFO, True, ActionRisk.LOSSLESS),
    RuleDefinition("OCR-003", "ocr_remediation", "Objective punctuation spacing errors should be corrected.", True, Severity.INFO, True, ActionRisk.LOW_RISK),
    RuleDefinition("OCR-004", "ocr_remediation", "Unambiguous English contraction apostrophe spacing should be corrected.", True, Severity.INFO, True, ActionRisk.LOW_RISK),
    RuleDefinition("OCR-005", "ocr_remediation", "Ambiguous OCR artifacts should be detected for review without automatic rewriting.", True, Severity.WARNING, False, None),
    RuleDefinition("RES-001", "resources", "Internal hrefs and image sources should resolve to manifest resources.", True, Severity.WARNING, False, None),
    RuleDefinition("R2M-001", "read2me_adaptation", "Spine documents should expose predictable block and paragraph summaries.", True, Severity.INFO, False, None),
)


def rules_as_dicts() -> list[dict[str, object]]:
    return [rule.to_dict() for rule in RULES]
