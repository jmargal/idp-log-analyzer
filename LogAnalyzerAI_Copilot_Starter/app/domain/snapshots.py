"""C4: agregados validados para persistencia atómica, nunca eventos ni archivos crudos.

El productor debe sanear los textos antes de construir estos modelos. La validación
estructural no detecta secretos ni sustituye al saneador de T15.
"""

import hashlib
from datetime import datetime, timedelta
from typing import Annotated, Literal, Self

from pydantic import (
    UUID4,
    BaseModel,
    ConfigDict,
    Field,
    NonNegativeInt,
    PositiveInt,
    field_validator,
    model_validator,
)

from app.domain.events import ISSUE_SEVERITIES, DetectedFormat, LogFormat, Severity, TemporalQuality
from app.domain.groups import GroupFingerprint

Sha256 = Annotated[str, Field(min_length=64, max_length=64, pattern=r"^[0-9a-f]{64}$")]
WarningCode = Literal[
    "UNPARSED_LINES",
    "PARTIAL_TIMESTAMP_COVERAGE",
    "UNZONED_TIMESTAMPS",
    "MIXED_TIMESTAMP_KINDS",
    "TRUNCATED_SAMPLE",
    "LIMITED_FORMAT_SUPPORT",
    "GENERIC_LOG_FORMAT",
    "REDACTION_APPLIED",
]


def _validate_time_range(first: datetime | None, last: datetime | None) -> None:
    if (first is None) != (last is None):
        raise ValueError("El intervalo temporal debe tener ambos extremos o ninguno")
    if (
        first is not None
        and last is not None
        and ((first.tzinfo is None) != (last.tzinfo is None) or first > last)
    ):
        raise ValueError("Intervalo temporal no comparable o invertido")


def _validate_path(path: str | None) -> None:
    if path is not None and ("?" in path or "#" in path):
        raise ValueError("La ruta no puede contener query ni fragmento")


class _SnapshotValue(BaseModel):
    model_config = ConfigDict(
        strict=True, frozen=True, extra="forbid", revalidate_instances="always"
    )

    @field_validator("*")
    @classmethod
    def validate_text(cls, value: object) -> object:
        if isinstance(value, str):
            if not value.strip() or "\x00" in value:
                raise ValueError("El texto no puede estar vacío ni contener NUL")
            try:
                value.encode("utf-8")
            except UnicodeEncodeError as error:
                raise ValueError("El texto debe ser UTF-8 válido tras el saneado") from error
        if (
            isinstance(value, datetime)
            and value.tzinfo is not None
            and value.utcoffset() != timedelta(0)
        ):
            raise ValueError("Las fechas con zona deben estar normalizadas a UTC")
        return value


class AnalysisMetadata(_SnapshotValue):
    id: UUID4
    application_name: Annotated[str, Field(min_length=1, max_length=120)] | None = None
    original_filename: Annotated[str, Field(min_length=1, max_length=255)]
    original_sha256: Sha256
    file_size_bytes: Annotated[int, Field(ge=1, le=2_097_152)]
    requested_format: LogFormat
    detected_format: DetectedFormat
    processing_status: Literal["COMPLETED", "COMPLETED_WITH_WARNINGS"]
    parser_version: str
    created_at: datetime
    completed_at: datetime

    @field_validator("original_filename")
    @classmethod
    def validate_filename(cls, value: str) -> str:
        if any(character in value for character in '/\\:<>|?*"') or value in {".", ".."}:
            raise ValueError("Se requiere un nombre base seguro, no una ruta")
        return value

    @field_validator("created_at", "completed_at")
    @classmethod
    def require_utc(cls, value: datetime) -> datetime:
        if value.utcoffset() != timedelta(0):
            raise ValueError("La fecha operativa debe estar en UTC")
        return value

    @model_validator(mode="after")
    def validate_metadata(self) -> Self:
        if (
            self.requested_format != LogFormat.AUTO
            and self.requested_format.value != self.detected_format.value
        ):
            raise ValueError("El formato explícito debe coincidir con el detectado")
        if self.completed_at < self.created_at:
            raise ValueError("completed_at no puede preceder a created_at")
        return self


class SeverityCounts(_SnapshotValue):
    TRACE: NonNegativeInt
    DEBUG: NonNegativeInt
    INFO: NonNegativeInt
    WARN: NonNegativeInt
    ERROR: NonNegativeInt
    CRITICAL: NonNegativeInt
    UNKNOWN: NonNegativeInt

    def count(self, severity: Severity) -> int:
        counts = {
            Severity.TRACE: self.TRACE,
            Severity.DEBUG: self.DEBUG,
            Severity.INFO: self.INFO,
            Severity.WARN: self.WARN,
            Severity.ERROR: self.ERROR,
            Severity.CRITICAL: self.CRITICAL,
            Severity.UNKNOWN: self.UNKNOWN,
        }
        return counts[severity]


class HttpStatusCounts(_SnapshotValue):
    informational: NonNegativeInt = Field(alias="1xx")
    success: NonNegativeInt = Field(alias="2xx")
    redirection: NonNegativeInt = Field(alias="3xx")
    client_error: NonNegativeInt = Field(alias="4xx")
    server_error: NonNegativeInt = Field(alias="5xx")


class HttpErrorRoute(_SnapshotValue):
    method: str
    path: Annotated[str, Field(min_length=1, max_length=500)]
    status: Annotated[int, Field(ge=400, le=599)]
    count: PositiveInt

    @field_validator("path")
    @classmethod
    def validate_path(cls, value: str) -> str:
        _validate_path(value)
        return value


class HttpSummary(_SnapshotValue):
    total_requests: PositiveInt
    status_classes: HttpStatusCounts
    top_error_routes: tuple[HttpErrorRoute, ...] = ()

    @model_validator(mode="after")
    def validate_counts(self) -> Self:
        if sum(self.status_classes.model_dump().values()) != self.total_requests:
            raise ValueError("Las clases HTTP deben sumar total_requests")
        if sum(route.count for route in self.top_error_routes) > (
            self.status_classes.client_error + self.status_classes.server_error
        ):
            raise ValueError("Las rutas de error superan las respuestas 4xx/5xx")
        keys = [(route.method, route.path, route.status) for route in self.top_error_routes]
        if len(set(keys)) != len(keys):
            raise ValueError("Las rutas de error deben ser únicas")
        return self


class TimelinePoint(_SnapshotValue):
    start: datetime
    events: NonNegativeInt
    issues: NonNegativeInt

    @model_validator(mode="after")
    def validate_counts(self) -> Self:
        if self.issues > self.events:
            raise ValueError("Las incidencias del intervalo superan sus eventos")
        return self


class Timeline(_SnapshotValue):
    bucket_minutes: PositiveInt
    timezone_mode: Literal["UTC", "LOCAL"]
    points: Annotated[tuple[TimelinePoint, ...], Field(min_length=1)]

    @model_validator(mode="after")
    def validate_points(self) -> Self:
        zoned = self.timezone_mode == "UTC"
        if any((point.start.tzinfo is not None) != zoned for point in self.points):
            raise ValueError("El modo de timeline debe coincidir con sus fechas")
        starts = [point.start for point in self.points]
        if starts != sorted(set(starts)):
            raise ValueError("Los intervalos deben ser únicos y estar ordenados")
        return self


class AnalysisStatistics(_SnapshotValue):
    total_lines: PositiveInt
    total_events: PositiveInt
    unparsed_lines: NonNegativeInt
    issue_events: NonNegativeInt
    unique_issue_groups: NonNegativeInt
    severity_counts: SeverityCounts
    http_summary: HttpSummary | None = None
    timeline: Timeline | None = None
    temporal_quality: TemporalQuality
    first_event_at: datetime | None = None
    last_event_at: datetime | None = None
    stats_schema_version: Literal[1] = 1

    @model_validator(mode="after")
    def validate_statistics(self) -> Self:
        if self.total_events + self.unparsed_lines > self.total_lines:
            raise ValueError("Los eventos y líneas no interpretadas superan las líneas físicas")
        if sum(self.severity_counts.count(level) for level in Severity) != self.total_events:
            raise ValueError("Los niveles deben sumar total_events")
        if (
            sum(self.severity_counts.count(level) for level in ISSUE_SEVERITIES)
            != self.issue_events
        ):
            raise ValueError("Los niveles de incidencia deben sumar issue_events")
        if self.unique_issue_groups > self.issue_events:
            raise ValueError("Los grupos no pueden superar las incidencias")
        _validate_time_range(self.first_event_at, self.last_event_at)
        comparable = self.temporal_quality in {TemporalQuality.ZONED, TemporalQuality.UNZONED}
        if comparable != (self.first_event_at is not None):
            raise ValueError("El intervalo global debe reflejar la calidad temporal")
        if self.first_event_at is not None:
            zoned = self.temporal_quality == TemporalQuality.ZONED
            if (self.first_event_at.tzinfo is not None) != zoned:
                raise ValueError("La zona del intervalo no coincide con temporal_quality")
        if self.timeline is not None:
            expected_mode = "UTC" if self.temporal_quality == TemporalQuality.ZONED else "LOCAL"
            if not comparable or self.timeline.timezone_mode != expected_mode:
                raise ValueError("Timeline incompatible con temporal_quality")
            if (
                sum(point.events for point in self.timeline.points) > self.total_events
                or sum(point.issues for point in self.timeline.points) > self.issue_events
            ):
                raise ValueError("Timeline supera los eventos reconocidos")
        if self.http_summary is not None and self.http_summary.total_requests > self.total_events:
            raise ValueError("Las peticiones HTTP superan los eventos reconocidos")
        return self


class IssueSample(_SnapshotValue):
    id: UUID4
    issue_group_id: UUID4
    sample_order: Annotated[int, Field(ge=1, le=3)]
    line_start: PositiveInt
    line_end: PositiveInt
    sanitized_excerpt: Annotated[str, Field(min_length=1, max_length=1200)]
    occurred_at: datetime | None = None

    @model_validator(mode="after")
    def validate_range(self) -> Self:
        if self.line_end < self.line_start:
            raise ValueError("El rango de líneas de la muestra está invertido")
        return self


class IssueGroup(_SnapshotValue):
    id: UUID4
    analysis_id: UUID4
    fingerprint: GroupFingerprint
    severity: Severity
    normalized_message: Annotated[str, Field(min_length=1, max_length=1000)]
    exception_type: Annotated[str, Field(max_length=200)] | None = None
    logger: Annotated[str, Field(max_length=255)] | None = None
    http_method: str | None = None
    http_path: Annotated[str, Field(max_length=500)] | None = None
    http_status: Annotated[int, Field(ge=100, le=599)] | None = None
    occurrences: PositiveInt
    first_seen: datetime | None = None
    last_seen: datetime | None = None
    created_at: datetime
    samples: Annotated[tuple[IssueSample, ...], Field(max_length=3)] = ()

    @field_validator("created_at")
    @classmethod
    def require_utc(cls, value: datetime) -> datetime:
        return AnalysisMetadata.require_utc(value)

    @model_validator(mode="after")
    def validate_group(self) -> Self:
        if self.severity not in ISSUE_SEVERITIES:
            raise ValueError("Solo WARN, ERROR y CRITICAL forman grupos")
        _validate_path(self.http_path)
        _validate_time_range(self.first_seen, self.last_seen)
        if len(self.samples) > self.occurrences:
            raise ValueError("No puede haber más muestras que ocurrencias")
        if len({sample.sample_order for sample in self.samples}) != len(self.samples):
            raise ValueError("Los órdenes de muestra deben ser únicos")
        if any(sample.issue_group_id != self.id for sample in self.samples):
            raise ValueError("Una muestra no puede pertenecer a otro grupo")
        return self


class SanitizedContext(_SnapshotValue):
    analysis_id: UUID4
    original_filename: Annotated[str, Field(min_length=1, max_length=255)]
    sanitized_markdown: str
    sanitized_sha256: Sha256
    original_size_bytes: Annotated[int, Field(ge=1, le=20_480)]
    sanitizer_version: str
    created_at: datetime

    @field_validator("original_filename")
    @classmethod
    def validate_filename(cls, value: str) -> str:
        AnalysisMetadata.validate_filename(value)
        if not value.lower().endswith(".md"):
            raise ValueError("El contexto debe tener extensión .md")
        return value

    @field_validator("created_at")
    @classmethod
    def require_utc(cls, value: datetime) -> datetime:
        return AnalysisMetadata.require_utc(value)

    @model_validator(mode="after")
    def validate_hash(self) -> Self:
        actual = hashlib.sha256(self.sanitized_markdown.encode("utf-8")).hexdigest()
        if actual != self.sanitized_sha256:
            raise ValueError("El hash del contexto debe corresponder al Markdown saneado")
        return self


class AnalysisWarning(_SnapshotValue):
    id: UUID4
    analysis_id: UUID4
    code: WarningCode
    message: str
    affected_lines: NonNegativeInt | None = None
    created_at: datetime

    @field_validator("created_at")
    @classmethod
    def require_utc(cls, value: datetime) -> datetime:
        return AnalysisMetadata.require_utc(value)


class AnalysisSnapshot(_SnapshotValue):
    metadata: AnalysisMetadata
    statistics: AnalysisStatistics
    groups: tuple[IssueGroup, ...]
    context: SanitizedContext | None = None
    warnings: tuple[AnalysisWarning, ...] = ()

    @model_validator(mode="after")
    def validate_snapshot(self) -> Self:
        analysis_id = self.metadata.id
        if (
            any(group.analysis_id != analysis_id for group in self.groups)
            or any(warning.analysis_id != analysis_id for warning in self.warnings)
            or (self.context is not None and self.context.analysis_id != analysis_id)
        ):
            raise ValueError("Todos los agregados deben pertenecer al mismo análisis")
        if len({group.id for group in self.groups}) != len(self.groups) or len(
            {group.fingerprint.value for group in self.groups}
        ) != len(self.groups):
            raise ValueError("IDs y huellas de grupo deben ser únicos por análisis")
        if self.statistics.unique_issue_groups != len(self.groups):
            raise ValueError("unique_issue_groups no coincide con los grupos")
        for severity in ISSUE_SEVERITIES:
            occurrences = sum(
                group.occurrences for group in self.groups if group.severity == severity
            )
            if occurrences != self.statistics.severity_counts.count(severity):
                raise ValueError("Las ocurrencias por nivel no coinciden con las estadísticas")
        samples = [sample for group in self.groups for sample in group.samples]
        if len({sample.id for sample in samples}) != len(samples):
            raise ValueError("Los IDs de muestra deben ser únicos")
        if any(sample.line_end > self.statistics.total_lines for sample in samples):
            raise ValueError("Las muestras no pueden exceder las líneas físicas")
        if len({warning.id for warning in self.warnings}) != len(self.warnings):
            raise ValueError("Los IDs de advertencia deben ser únicos")
        if any(
            warning.affected_lines is not None
            and warning.affected_lines > self.statistics.total_lines
            for warning in self.warnings
        ):
            raise ValueError("Las líneas afectadas superan las líneas físicas")
        quality_warning = any(warning.code != "REDACTION_APPLIED" for warning in self.warnings)
        if quality_warning and self.metadata.processing_status != "COMPLETED_WITH_WARNINGS":
            raise ValueError("Las advertencias de calidad deben reflejarse en processing_status")
        if not self.warnings and self.metadata.processing_status != "COMPLETED":
            raise ValueError("Un análisis sin advertencias debe estar COMPLETED")
        for group in self.groups:
            if group.first_seen is not None:
                if self.statistics.first_event_at is None:
                    raise ValueError("Sin tiempo global comparable no se admiten fechas de grupo")
                if (group.first_seen.tzinfo is None) != (
                    self.statistics.first_event_at.tzinfo is None
                ):
                    raise ValueError("La zona del grupo no coincide con la del análisis")
                if group.first_seen < self.statistics.first_event_at or (
                    self.statistics.last_event_at is not None
                    and group.last_seen is not None
                    and group.last_seen > self.statistics.last_event_at
                ):
                    raise ValueError("El intervalo del grupo excede el intervalo del análisis")
        return self
