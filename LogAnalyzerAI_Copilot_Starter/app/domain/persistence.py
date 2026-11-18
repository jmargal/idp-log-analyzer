"""C6: persistencia atomica de snapshots y consultas sin HTTP, ORM o datos crudos."""

from datetime import UTC, datetime
from typing import Generic, Literal, Protocol, Self, TypeVar, runtime_checkable
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.domain.events import DetectedFormat, Severity
from app.domain.snapshots import AnalysisSnapshot, IssueGroup

Item = TypeVar("Item")
ProcessingStatus = Literal["COMPLETED", "COMPLETED_WITH_WARNINGS"]
DiagnosisStatus = Literal["NOT_REQUESTED", "IN_PROGRESS", "COMPLETED", "FAILED"]


class PersistenceError(RuntimeError):
    """Fallo de almacenamiento sin SQL, parametros ni contenido de entrada."""


class PersistenceConflictError(PersistenceError):
    """La escritura colisiona con una identidad o clave ya existente."""


class PersistenceDataError(PersistenceError):
    """Los datos almacenados no satisfacen el contrato de lectura."""


class DiagnosisInProgressError(PersistenceError):
    """Otra operacion no puede interrumpir un diagnostico en curso."""


class _Value(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")


class _Pagination(_Value):
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)


class AnalysisQuery(_Pagination):
    application: str | None = Field(default=None, min_length=1, max_length=120)
    detected_format: DetectedFormat | None = None
    status: ProcessingStatus | None = None
    created_from: datetime | None = None
    created_to: datetime | None = None
    sort: Literal["created_at_desc", "created_at_asc"] = "created_at_desc"

    @field_validator("application")
    @classmethod
    def validate_application(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("La aplicacion no puede estar vacia.")
        return value

    @field_validator("created_from", "created_to")
    @classmethod
    def normalize_date(cls, value: datetime | None) -> datetime | None:
        if value is None:
            return None
        if value.utcoffset() is None:
            raise ValueError("Los filtros de fecha requieren zona horaria.")
        try:
            return value.astimezone(UTC)
        except OverflowError as error:
            raise ValueError("La fecha no se puede representar en UTC.") from error

    @model_validator(mode="after")
    def validate_range(self) -> Self:
        if self.created_from and self.created_to and self.created_from > self.created_to:
            raise ValueError("El intervalo de fechas esta invertido.")
        return self


class GroupQuery(_Pagination):
    severity: Literal[Severity.WARN, Severity.ERROR, Severity.CRITICAL] | None = None
    exception_type: str | None = Field(default=None, min_length=1, max_length=200)
    sort: Literal["occurrences_desc", "first_seen_asc", "last_seen_desc"] = "occurrences_desc"

    @field_validator("exception_type")
    @classmethod
    def validate_exception(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("La excepcion no puede estar vacia.")
        return value


class Page(_Pagination, Generic[Item]):
    items: tuple[Item, ...]
    total: int = Field(ge=0)

    @property
    def total_pages(self) -> int:
        return (self.total + self.page_size - 1) // self.page_size

    @property
    def has_next(self) -> bool:
        return self.page < self.total_pages


class AnalysisSummary(_Value):
    id: UUID
    application: str | None
    filename: str
    format: DetectedFormat
    status: ProcessingStatus
    created_at: datetime
    total_events: int
    error_count: int
    warning_count: int
    unique_issue_groups: int
    context_provided: bool
    diagnosis_status: DiagnosisStatus


class StoredDiagnosis(_Value):
    status: Literal["IN_PROGRESS", "COMPLETED", "FAILED"]
    used_context: bool
    generated_at: datetime | None
    last_error_code: str | None
    result: dict[str, object] | None
    provider: str | None
    model: str | None


class DiagnosisClaim(_Value):
    analysis_id: UUID
    requested_at: datetime
    used_context: bool

    @field_validator("requested_at")
    @classmethod
    def normalize_requested_at(cls, value: datetime) -> datetime:
        if value.utcoffset() is None:
            raise ValueError("El intento requiere fecha con zona horaria.")
        return value.astimezone(UTC)


@runtime_checkable
class PersistenceGateway(Protocol):
    def save(self, snapshot: AnalysisSnapshot) -> None:
        """Insertar el agregado completo o revertirlo; nunca sobrescribir ni sanear."""
        ...

    def get(self, analysis_id: UUID) -> AnalysisSnapshot | None: ...

    def get_diagnosis(self, analysis_id: UUID) -> StoredDiagnosis | None:
        """Leer el estado/resultado guardado sin iniciar ni actualizar IA."""
        ...

    def list_analyses(self, query: AnalysisQuery) -> Page[AnalysisSummary]: ...

    def list_groups(self, analysis_id: UUID, query: GroupQuery) -> Page[IssueGroup] | None:
        """None si no existe el analisis; pagina vacia si no hay coincidencias."""
        ...

    def delete(self, analysis_id: UUID) -> bool:
        """Borrar por cascada; False si no existe; rechazar IN_PROGRESS atomicamente."""
        ...


@runtime_checkable
class DiagnosisGateway(PersistenceGateway, Protocol):
    def begin_diagnosis(
        self, analysis_id: UUID, *, force: bool = False, requested_at: datetime
    ) -> DiagnosisClaim | StoredDiagnosis | None: ...

    def complete_diagnosis(self, claim: DiagnosisClaim, diagnosis: StoredDiagnosis) -> bool:
        """Finalizar solo el intento activo; False si ya no coincide."""
        ...

    def fail_diagnosis(
        self, claim: DiagnosisClaim, *, error_code: str, updated_at: datetime
    ) -> bool: ...
