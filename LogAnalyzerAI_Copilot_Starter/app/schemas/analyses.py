"""DTOs publicos v1 y conversion explicita desde C4, sin acceso a almacenamiento."""

from datetime import UTC, datetime
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.core.errors import ErrorCode
from app.domain.events import DetectedFormat, LogFormat, Severity, TemporalQuality
from app.domain.persistence import AnalysisSummary, DiagnosisStatus, ProcessingStatus
from app.domain.snapshots import (
    AnalysisSnapshot,
    HttpSummary,
    SeverityCounts,
    Timeline,
    WarningCode,
)
from app.domain.snapshots import IssueGroup as StoredGroup


class _DTO(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")


class StatisticsDTO(_DTO):
    total_lines: int
    total_events: int
    unparsed_lines: int
    severity_counts: SeverityCounts
    issue_events: int
    unique_issue_groups: int
    temporal_quality: TemporalQuality
    first_event_at: datetime | None
    last_event_at: datetime | None
    http_summary: HttpSummary | None
    timeline: Timeline | None


class ContextInfoDTO(_DTO):
    provided: bool
    filename: str | None
    size_bytes: int | None
    status: Literal["PROCESSED", "NOT_PROVIDED"]


class WarningDTO(_DTO):
    code: WarningCode
    message: str
    affected_lines: int | None


class PaginationDTO(_DTO):
    page: int
    page_size: int
    total: int
    total_pages: int
    has_next: bool


class AnalysisSummaryDTO(AnalysisSummary):
    pass


class HistoryDTO(_DTO):
    items: tuple[AnalysisSummaryDTO, ...]
    pagination: PaginationDTO


class SampleDTO(_DTO):
    line_start: int
    line_end: int
    excerpt: str


class IssueGroupDTO(_DTO):
    id: UUID
    severity: Severity
    fingerprint: str
    normalized_message: str
    exception_type: str | None
    logger: str | None
    http_method: str | None
    http_path: str | None
    http_status: int | None
    occurrences: int
    first_seen: datetime | None
    last_seen: datetime | None
    samples: tuple[SampleDTO, ...]


class IssuesDTO(_DTO):
    analysis_id: UUID
    items: tuple[IssueGroupDTO, ...]
    pagination: PaginationDTO


class DiagnosisStatusDTO(_DTO):
    status: Literal["NOT_REQUESTED", "IN_PROGRESS", "COMPLETED"] = "NOT_REQUESTED"
    used_context: bool = False
    generated_at: datetime | None = None


class FailedDiagnosisStatusDTO(_DTO):
    status: Literal["FAILED"] = "FAILED"
    used_context: bool
    generated_at: None = None
    last_error_code: ErrorCode


class HypothesisDTO(_DTO):
    title: str
    confidence: Literal["LOW", "MEDIUM", "HIGH"]
    reasoning: str
    evidence_group_ids: tuple[UUID, ...]
    context_only: bool


class RecommendationDTO(_DTO):
    priority: int
    action: str
    related_group_ids: tuple[UUID, ...]


class DiagnosisDTO(_DTO):
    status: Literal["COMPLETED"]
    assessment: Literal["EVIDENCE_FOUND", "INSUFFICIENT_EVIDENCE"]
    summary: str
    used_context: bool
    hypotheses: tuple[HypothesisDTO, ...]
    recommendations: tuple[RecommendationDTO, ...]
    limitations: tuple[str, ...]
    provider: str
    model: str
    generated_at: datetime
    cached: bool


class DiagnosedAnalysisDTO(_DTO):
    analysis_id: UUID
    diagnosis: DiagnosisDTO


class CreatedAnalysisDTO(_DTO):
    id: UUID
    application: str | None
    filename: str
    requested_format: LogFormat
    format: DetectedFormat
    status: ProcessingStatus
    created_at: datetime
    completed_at: datetime
    statistics: StatisticsDTO
    context: ContextInfoDTO
    warnings: tuple[WarningDTO, ...]
    diagnosis_status: DiagnosisStatus = "NOT_REQUESTED"


class AnalysisDetailDTO(_DTO):
    id: UUID
    application: str | None
    filename: str
    file_size_bytes: int
    file_sha256: str
    requested_format: LogFormat
    format: DetectedFormat
    status: ProcessingStatus
    parser_version: str
    created_at: datetime
    completed_at: datetime
    statistics: StatisticsDTO
    context: ContextInfoDTO
    warnings: tuple[WarningDTO, ...]
    diagnosis: DiagnosisStatusDTO | FailedDiagnosisStatusDTO


class ReportAnalysisDTO(_DTO):
    application: str | None
    filename: str
    format: DetectedFormat
    status: ProcessingStatus


class ReportIssueDTO(_DTO):
    id: UUID
    severity: Severity
    normalized_message: str
    occurrences: int
    exception_type: str | None


class ReportDTO(_DTO):
    analysis_id: UUID
    report_version: Literal[1] = 1
    generated_from_stored_data_at: datetime
    analysis: ReportAnalysisDTO
    statistics: StatisticsDTO
    context: ContextInfoDTO
    warnings: tuple[WarningDTO, ...]
    issue_groups_total: int
    issues_truncated: bool
    top_issues: tuple[ReportIssueDTO, ...]
    diagnosis_status: DiagnosisStatus
    diagnosis: DiagnosisDTO | None


ComparisonChange = Literal["NEW", "INCREASED", "DECREASED", "RESOLVED", "UNCHANGED"]


class ComparedAnalysisDTO(_DTO):
    id: UUID
    application: str | None
    filename: str
    format: DetectedFormat
    created_at: datetime
    total_events: int
    issue_events: int
    error_count: int
    warning_count: int
    unique_issue_groups: int


class ComparisonSummaryDTO(_DTO):
    new: int
    increased: int
    decreased: int
    resolved: int
    unchanged: int
    total_events_delta: int
    issue_events_delta: int
    error_count_delta: int
    warning_count_delta: int


class GroupComparisonDTO(_DTO):
    change: ComparisonChange
    fingerprint: str
    severity: Severity
    normalized_message: str
    exception_type: str | None
    logger: str | None
    http_method: str | None
    http_path: str | None
    http_status: int | None
    baseline_group_id: UUID | None
    current_group_id: UUID | None
    baseline_occurrences: int
    current_occurrences: int
    delta: int


class AnalysisComparisonDTO(_DTO):
    comparison_version: Literal[1] = 1
    baseline: ComparedAnalysisDTO
    current: ComparedAnalysisDTO
    same_format: bool
    same_application: bool
    summary: ComparisonSummaryDTO
    items_total: int
    items_truncated: bool
    items: tuple[GroupComparisonDTO, ...]


class FollowUpTurnDTO(_DTO):
    role: Literal["user", "assistant"]
    content: Annotated[str, Field(min_length=1, max_length=4000)]

    @model_validator(mode="after")
    def content_is_not_blank(self) -> Self:
        if not self.content.strip():
            raise ValueError("El mensaje no puede estar vacio.")
        return self


class FollowUpQuestionDTO(_DTO):
    question: Annotated[str, Field(min_length=1, max_length=1200)]
    history: list[FollowUpTurnDTO] = Field(default_factory=list, max_length=8)

    @model_validator(mode="after")
    def question_is_not_blank(self) -> Self:
        if not self.question.strip():
            raise ValueError("La pregunta no puede estar vacia.")
        return self


class FollowUpAnswerDTO(_DTO):
    answer: Annotated[str, Field(min_length=1, max_length=4000)]

    @model_validator(mode="after")
    def answer_is_not_blank(self) -> Self:
        if not self.answer.strip():
            raise ValueError("La respuesta no puede estar vacia.")
        return self


def creation_dto(snapshot: AnalysisSnapshot) -> CreatedAnalysisDTO:
    metadata = snapshot.metadata
    context = snapshot.context
    return CreatedAnalysisDTO(
        id=metadata.id,
        application=metadata.application_name,
        filename=metadata.original_filename,
        requested_format=metadata.requested_format,
        format=metadata.detected_format,
        status=metadata.processing_status,
        created_at=metadata.created_at,
        completed_at=metadata.completed_at,
        statistics=StatisticsDTO.model_validate(
            snapshot.statistics.model_dump(by_alias=True, exclude={"stats_schema_version"})
        ),
        context=ContextInfoDTO(
            provided=context is not None,
            filename=None if context is None else context.original_filename,
            size_bytes=None if context is None else context.original_size_bytes,
            status="NOT_PROVIDED" if context is None else "PROCESSED",
        ),
        warnings=tuple(
            WarningDTO(
                code=warning.code, message=warning.message, affected_lines=warning.affected_lines
            )
            for warning in snapshot.warnings
        ),
    )


def issue_dto(group: StoredGroup) -> IssueGroupDTO:
    return IssueGroupDTO(
        id=group.id,
        severity=group.severity,
        fingerprint=group.fingerprint.value,
        normalized_message=group.normalized_message,
        exception_type=group.exception_type,
        logger=group.logger,
        http_method=group.http_method,
        http_path=group.http_path,
        http_status=group.http_status,
        occurrences=group.occurrences,
        first_seen=group.first_seen,
        last_seen=group.last_seen,
        samples=tuple(
            SampleDTO(
                line_start=sample.line_start,
                line_end=sample.line_end,
                excerpt=sample.sanitized_excerpt,
            )
            for sample in sorted(group.samples, key=lambda sample: sample.sample_order)
        ),
    )


def detail_dto(
    snapshot: AnalysisSnapshot, diagnosis: DiagnosisStatusDTO | FailedDiagnosisStatusDTO
) -> AnalysisDetailDTO:
    created = creation_dto(snapshot)
    return AnalysisDetailDTO(
        **created.model_dump(exclude={"diagnosis_status", "statistics", "context", "warnings"}),
        statistics=created.statistics,
        context=created.context,
        warnings=created.warnings,
        file_size_bytes=snapshot.metadata.file_size_bytes,
        file_sha256=snapshot.metadata.original_sha256,
        parser_version=snapshot.metadata.parser_version,
        diagnosis=diagnosis,
    )


def report_dto(
    snapshot: AnalysisSnapshot, status: DiagnosisStatus, diagnosis: DiagnosisDTO | None
) -> ReportDTO:
    created = creation_dto(snapshot)
    groups = sorted(snapshot.groups, key=lambda group: (-group.occurrences, str(group.id)))
    return ReportDTO(
        analysis_id=snapshot.metadata.id,
        generated_from_stored_data_at=datetime.now(UTC),
        analysis=ReportAnalysisDTO(
            application=created.application,
            filename=created.filename,
            format=created.format,
            status=created.status,
        ),
        statistics=created.statistics,
        context=created.context,
        warnings=created.warnings,
        issue_groups_total=len(groups),
        issues_truncated=len(groups) > 50,
        top_issues=tuple(
            ReportIssueDTO(
                id=group.id,
                severity=group.severity,
                normalized_message=group.normalized_message,
                occurrences=group.occurrences,
                exception_type=group.exception_type,
            )
            for group in groups[:50]
        ),
        diagnosis_status=status,
        diagnosis=diagnosis,
    )
