from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum


class ExecutionMode(str, Enum):
    STRICT = "strict"
    PERMISSIVE = "permissive"


@dataclass(slots=True)
class NormalizerConfig:
    mode: ExecutionMode = ExecutionMode.PERMISSIVE
    dry_run: bool = False
    extract_debug_dir: str | None = None
    report_path: str | None = None
    enabled_rules: set[str] = field(default_factory=set)
    disabled_rules: set[str] = field(default_factory=set)
    pretty_print_xhtml: bool = False
    detect_duplicates: bool = True
    cleanup_whitespace: bool = True
    simplify_wrappers: bool = True
    ocr_remediation: bool | None = None
    ocr_language: str | None = None

    @classmethod
    def strict(cls, **overrides: object) -> "NormalizerConfig":
        return cls(mode=ExecutionMode.STRICT, **overrides)

    @classmethod
    def permissive(cls, **overrides: object) -> "NormalizerConfig":
        return cls(mode=ExecutionMode.PERMISSIVE, **overrides)

    def is_strict(self) -> bool:
        return self.mode == ExecutionMode.STRICT

    def should_apply_ocr_remediation(self) -> bool:
        if self.ocr_remediation is not None:
            return self.ocr_remediation
        return not self.is_strict()

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["mode"] = self.mode.value
        data["enabled_rules"] = sorted(self.enabled_rules)
        data["disabled_rules"] = sorted(self.disabled_rules)
        return data
