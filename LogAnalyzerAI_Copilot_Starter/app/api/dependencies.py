"""Dependencias HTTP: repositorio de la aplicacion y validacion de consultas v1."""

from datetime import UTC, datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import Depends, Path, Query, Request
from pydantic import ValidationError

from app.api.accounts import require_access
from app.core.errors import AppError, ErrorCode
from app.db.repository import SQLitePersistenceGateway
from app.domain.accounts import UserIdentity
from app.domain.events import DetectedFormat, Severity
from app.domain.persistence import (
    AnalysisQuery,
    DiagnosisGateway,
    GroupQuery,
    PersistenceGateway,
    ProcessingStatus,
)


def get_gateway(
    request: Request, user: Annotated[UserIdentity | None, Depends(require_access)]
) -> PersistenceGateway:
    if user is not None:
        return SQLitePersistenceGateway(request.app.state.database_engine, owner_id=user.id)
    gateway: PersistenceGateway = request.app.state.persistence
    return gateway


Gateway = Annotated[PersistenceGateway, Depends(get_gateway)]


def get_diagnosis_gateway(gateway: Gateway) -> DiagnosisGateway:
    if not isinstance(gateway, DiagnosisGateway):
        raise AppError(ErrorCode.PERSISTENCE_ERROR)
    return gateway


DiagnosisStore = Annotated[DiagnosisGateway, Depends(get_diagnosis_gateway)]
UUID4_PATTERN = r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"


def read_analysis_id(
    analysis_id: Annotated[
        str,
        Path(
            pattern=UUID4_PATTERN,
            json_schema_extra={"format": "uuid"},
        ),
    ],
) -> UUID:
    return UUID(analysis_id)


AnalysisID = Annotated[UUID, Depends(read_analysis_id)]


def read_baseline_id(
    baseline_id: Annotated[
        str,
        Query(
            pattern=UUID4_PATTERN,
            description="Analisis de referencia (anterior) con el que comparar.",
            json_schema_extra={"format": "uuid"},
        ),
    ],
) -> UUID:
    return UUID(baseline_id)


BaselineID = Annotated[UUID, Depends(read_baseline_id)]


def _date(value: str | None) -> datetime | None:
    if value is None:
        return None
    try:
        if "T" not in value and "t" not in value:
            raise ValueError
        parsed = datetime.fromisoformat(value)
        if parsed.utcoffset() is None:
            raise ValueError
        return parsed.astimezone(UTC)
    except (ValueError, OverflowError):
        raise AppError(ErrorCode.INVALID_DATE_RANGE) from None


def history_query(
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    application: Annotated[str | None, Query(min_length=1, max_length=120)] = None,
    format: DetectedFormat | None = None,
    status: ProcessingStatus | None = None,
    created_from: Annotated[str | None, Query(json_schema_extra={"format": "date-time"})] = None,
    created_to: Annotated[str | None, Query(json_schema_extra={"format": "date-time"})] = None,
    sort: Literal["created_at_desc", "created_at_asc"] = "created_at_desc",
) -> AnalysisQuery:
    lower, upper = _date(created_from), _date(created_to)
    if lower is not None and upper is not None and lower > upper:
        raise AppError(ErrorCode.INVALID_DATE_RANGE)
    try:
        return AnalysisQuery(
            page=page,
            page_size=page_size,
            application=application,
            detected_format=format,
            status=status,
            created_from=lower,
            created_to=upper,
            sort=sort,
        )
    except ValidationError:
        raise AppError(ErrorCode.INVALID_FIELD) from None


def groups_query(
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    severity: Literal[Severity.WARN, Severity.ERROR, Severity.CRITICAL] | None = None,
    exception_type: Annotated[str | None, Query(min_length=1, max_length=200)] = None,
    sort: Literal["occurrences_desc", "first_seen_asc", "last_seen_desc"] = "occurrences_desc",
) -> GroupQuery:
    try:
        return GroupQuery(
            page=page,
            page_size=page_size,
            severity=severity,
            exception_type=exception_type,
            sort=sort,
        )
    except ValidationError:
        raise AppError(ErrorCode.INVALID_FIELD) from None
