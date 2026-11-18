"""DTO exclusivo de la vista previa local autorizada en ADR-014."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from app.domain.events import DetectedFormat, NormalizedLogEvent, Severity
from app.domain.snapshots import AnalysisStatistics


class PreviewSample(BaseModel):
    line_start: int
    line_end: int
    occurred_at: datetime | None
    excerpt: str
    truncated: bool


class PreviewIssueGroup(BaseModel):
    id: UUID
    fingerprint: str
    fingerprint_version: str
    severity: Severity
    normalized_message: str
    exception_type: str | None
    logger: str | None
    http_method: str | None
    http_path: str | None
    http_status: int | None
    occurrences: int
    first_seen: datetime | None
    last_seen: datetime | None
    samples: tuple[PreviewSample, ...]


class PreviewWarning(BaseModel):
    code: str
    message: str
    affected_lines: int | None = None


class PreviewContext(BaseModel):
    filename: str
    original_size_bytes: int
    sanitized_markdown: str
    sanitizer_version: str


class PreviewSanitization(BaseModel):
    version: str
    redaction_count: int
    truncated_texts: int


class PreviewResponse(BaseModel):
    filename: str
    application: str | None
    detected_format: DetectedFormat
    total_lines: int
    total_events: int
    unparsed_lines: int
    blank_lines: int
    severity_counts: dict[Severity, int]
    events: tuple[NormalizedLogEvent, ...]
    events_truncated: bool
    statistics: AnalysisStatistics
    groups: tuple[PreviewIssueGroup, ...]
    warnings: tuple[PreviewWarning, ...]
    context: PreviewContext | None
    sanitization: PreviewSanitization
