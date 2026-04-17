from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any


class Severity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    FATAL = "fatal"


class ActionRisk(str, Enum):
    LOSSLESS = "lossless"
    LOW_RISK = "low_risk"
    REVIEW_REQUIRED = "review_required"


@dataclass(slots=True)
class Issue:
    issue_id: str
    rule_id: str
    severity: Severity
    message: str
    file_path: str | None = None
    logical_location: str | None = None
    evidence: str | None = None
    auto_fixed: bool = False
    review_required: bool = False


@dataclass(slots=True)
class Action:
    action_id: str
    rule_id: str
    message: str
    file_path: str | None = None
    risk: ActionRisk = ActionRisk.LOSSLESS


@dataclass(slots=True)
class Correction:
    correction_id: str
    rule_id: str
    file_path: str
    before: str
    after: str
    confidence: float
    applied: bool
    review_required: bool
    reason: str
    context: str | None = None


@dataclass(slots=True)
class FileSummary:
    file_path: str
    media_type: str | None = None
    changed: bool = False
    issues: int = 0
    actions: int = 0
    text_chars: int = 0
    paragraphs: int = 0


@dataclass(slots=True)
class NormalizationResult:
    success: bool
    input_path: Path
    output_path: Path | None
    mode: str
    issues: list[Issue] = field(default_factory=list)
    actions: list[Action] = field(default_factory=list)
    corrections: list[Correction] = field(default_factory=list)
    file_summaries: dict[str, FileSummary] = field(default_factory=dict)
    fatal_errors: list[str] = field(default_factory=list)
    statistics: dict[str, Any] = field(default_factory=dict)
    started_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    completed_at: str | None = None

    def finish(self, success: bool | None = None) -> "NormalizationResult":
        if success is not None:
            self.success = success
        self.completed_at = datetime.now(timezone.utc).isoformat()
        self.statistics["issue_counts_by_severity"] = self.issue_counts_by_severity()
        self.statistics["action_counts_by_rule"] = self.action_counts_by_rule()
        return self

    def add_issue(self, issue: Issue) -> None:
        self.issues.append(issue)
        if issue.file_path:
            summary = self.file_summaries.setdefault(issue.file_path, FileSummary(issue.file_path))
            summary.issues += 1
        if issue.severity == Severity.FATAL:
            self.fatal_errors.append(issue.message)

    def add_action(self, action: Action) -> None:
        self.actions.append(action)
        if action.file_path:
            summary = self.file_summaries.setdefault(action.file_path, FileSummary(action.file_path))
            summary.actions += 1
            summary.changed = True

    def add_correction(self, correction: Correction) -> None:
        self.corrections.append(correction)
        summary = self.file_summaries.setdefault(correction.file_path, FileSummary(correction.file_path))
        if correction.applied:
            summary.changed = True

    def issue_counts_by_severity(self) -> dict[str, int]:
        counts = {severity.value: 0 for severity in Severity}
        for issue in self.issues:
            counts[issue.severity.value] += 1
        return counts

    def action_counts_by_rule(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for action in self.actions:
            counts[action.rule_id] = counts.get(action.rule_id, 0) + 1
        return counts

    def to_dict(self) -> dict[str, Any]:
        return _json_ready(asdict(self))


def _json_ready(value: Any) -> Any:
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, dict):
        return {str(key): _json_ready(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_json_ready(item) for item in value]
    return value
