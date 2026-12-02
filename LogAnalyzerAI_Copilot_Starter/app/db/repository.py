"""Adaptador C6: agregados atomicos, consultas parametrizadas y conexiones efimeras."""

import json
import sqlite3
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import delete, func, literal, select, update
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.engine import Connection, Engine, RowMapping
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.sql.elements import ColumnElement

from app.core.errors import ErrorCode
from app.db.models import (
    AIDiagnosis,
    Analysis,
    AnalysisContext,
    AnalysisStatistics,
    AnalysisWarning,
    Base,
    IssueGroup,
    IssueSample,
)
from app.domain.persistence import (
    AnalysisQuery,
    AnalysisSummary,
    DiagnosisClaim,
    DiagnosisInProgressError,
    GroupQuery,
    Page,
    PersistenceConflictError,
    PersistenceDataError,
    PersistenceError,
    StoredDiagnosis,
)
from app.domain.snapshots import AnalysisMetadata, AnalysisSnapshot
from app.domain.snapshots import AnalysisStatistics as SnapshotStatistics
from app.domain.snapshots import IssueGroup as SnapshotGroup


def _stamp(value: datetime | None) -> str | None:
    return (
        None if value is None else value.isoformat(timespec="microseconds").replace("+00:00", "Z")
    )


def _json(value: object) -> str:
    return json.dumps(value, ensure_ascii=True, separators=(",", ":"), sort_keys=True)


def _decode(value: object) -> object:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError("El campo JSON almacenado no es texto.")
    decoded: object = json.loads(value)
    return decoded


def _casefold(value: str | None) -> str | None:
    return None if value is None else value.casefold()


def _stored_diagnosis(row: RowMapping) -> StoredDiagnosis:
    return StoredDiagnosis.model_validate_json(
        _json(
            {
                "status": row["status"],
                "used_context": bool(row["used_context"]),
                "generated_at": row["generated_at"],
                "last_error_code": row["last_error_code"],
                "result": _decode(row["result_json"]),
                "provider": row["provider"],
                "model": row["model_name"],
            }
        )
    )


def _metadata(row: RowMapping) -> dict[str, object]:
    return {name: row[name] for name in AnalysisMetadata.model_fields}


def _statistics(row: RowMapping) -> dict[str, object]:
    if row["analysis_id"] is None:
        raise ValueError("Faltan estadisticas del analisis.")
    payload = {
        column.name: row[column.name]
        for column in Base.metadata.tables["analysis_statistics"].columns
    }
    payload.pop("analysis_id")
    for field in ("severity_counts", "http_summary", "timeline"):
        payload[field] = _decode(payload.pop(f"{field}_json"))
    return payload


def _groups(
    connection: Connection, rows: Sequence[RowMapping], *, analysis_id: UUID | None = None
) -> list[dict[str, object]]:
    if not rows:
        return []
    statement = select(IssueSample).order_by(IssueSample.issue_group_id, IssueSample.sample_order)
    if analysis_id is None:
        statement = statement.where(IssueSample.issue_group_id.in_([row["id"] for row in rows]))
    else:
        statement = statement.join(IssueGroup, IssueSample.issue_group_id == IssueGroup.id).where(
            IssueGroup.analysis_id == str(analysis_id)
        )
    samples: dict[str, list[dict[str, object]]] = {}
    for sample in connection.execute(statement).mappings():
        samples.setdefault(sample["issue_group_id"], []).append(dict(sample))
    groups = []
    for row in rows:
        group: dict[str, object] = dict(row)
        group["fingerprint"] = {
            "value": group.pop("fingerprint"),
            "version": group.pop("fingerprint_version"),
        }
        group["samples"] = samples.get(row["id"], [])
        groups.append(group)
    return groups


class SQLitePersistenceGateway:
    def __init__(self, engine: Engine, *, owner_id: UUID | None = None) -> None:
        self._engine = engine
        self._owner_id = owner_id

    def _owned(self) -> tuple[ColumnElement[bool], ...]:
        return () if self._owner_id is None else (Analysis.owner_id == str(self._owner_id),)

    @staticmethod
    def _columns() -> tuple[ColumnElement[str | None], ...]:
        return tuple(column for column in Analysis.__table__.columns if column.name != "owner_id")

    @contextmanager
    def _transaction(self) -> Iterator[Connection]:
        try:
            with self._engine.begin() as connection:
                driver = connection.connection.dbapi_connection
                if not isinstance(driver, sqlite3.Connection):
                    raise PersistenceError("El repositorio requiere SQLite.")
                driver.create_function("unicode_casefold", 1, _casefold, deterministic=True)
                yield connection
        except IntegrityError as error:
            if isinstance(error.orig, sqlite3.IntegrityError) and error.orig.sqlite_errorcode in (
                sqlite3.SQLITE_CONSTRAINT_PRIMARYKEY,
                sqlite3.SQLITE_CONSTRAINT_UNIQUE,
            ):
                raise PersistenceConflictError(
                    "Ya existe una identidad o clave del agregado."
                ) from None
            raise PersistenceError(
                "La operacion incumple la integridad del almacenamiento."
            ) from None
        except SQLAlchemyError:
            raise PersistenceError("No se pudo completar la operacion de almacenamiento.") from None
        except (ValueError, TypeError, KeyError, OverflowError):
            raise PersistenceDataError(
                "Los datos no satisfacen el contrato de persistencia."
            ) from None

    def save(self, snapshot: AnalysisSnapshot) -> None:
        try:
            snapshot = AnalysisSnapshot.model_validate_json(snapshot.model_dump_json(by_alias=True))
        except ValueError:
            raise PersistenceDataError("El snapshot no satisface el contrato C4.") from None
        metadata = snapshot.metadata.model_dump(mode="json")
        metadata.update(
            created_at=_stamp(snapshot.metadata.created_at),
            completed_at=_stamp(snapshot.metadata.completed_at),
        )
        if self._owner_id is not None:
            metadata["owner_id"] = str(self._owner_id)
        statistics = snapshot.statistics.model_dump(mode="json", by_alias=True)
        statistics.update(
            analysis_id=str(snapshot.metadata.id),
            first_event_at=_stamp(snapshot.statistics.first_event_at),
            last_event_at=_stamp(snapshot.statistics.last_event_at),
        )
        for field in ("severity_counts", "http_summary", "timeline"):
            value = statistics.pop(field)
            statistics[f"{field}_json"] = None if value is None else _json(value)
        with self._transaction() as connection:
            connection.execute(Base.metadata.tables["analyses"].insert(), metadata)
            connection.execute(Base.metadata.tables["analysis_statistics"].insert(), statistics)
            if snapshot.context is not None:
                context = snapshot.context.model_dump(mode="json")
                context["created_at"] = _stamp(snapshot.context.created_at)
                connection.execute(Base.metadata.tables["analysis_contexts"].insert(), context)
            for group in snapshot.groups:
                values = group.model_dump(mode="json")
                values.pop("samples")
                values["fingerprint"] = group.fingerprint.value
                values["fingerprint_version"] = group.fingerprint.version
                values.update(
                    created_at=_stamp(group.created_at),
                    first_seen=_stamp(group.first_seen),
                    last_seen=_stamp(group.last_seen),
                )
                connection.execute(Base.metadata.tables["issue_groups"].insert(), values)
                if group.samples:
                    connection.execute(
                        Base.metadata.tables["issue_samples"].insert(),
                        [
                            {
                                **sample.model_dump(mode="json"),
                                "occurred_at": _stamp(sample.occurred_at),
                            }
                            for sample in group.samples
                        ],
                    )
            if snapshot.warnings:
                connection.execute(
                    Base.metadata.tables["analysis_warnings"].insert(),
                    [
                        {
                            **warning.model_dump(mode="json"),
                            "created_at": _stamp(warning.created_at),
                        }
                        for warning in snapshot.warnings
                    ],
                )

    def get(self, analysis_id: UUID) -> AnalysisSnapshot | None:
        with self._transaction() as connection:
            row = (
                connection.execute(
                    select(*self._columns()).where(Analysis.id == str(analysis_id), *self._owned())
                )
                .mappings()
                .one_or_none()
            )
            if row is None:
                return None
            statistics = (
                connection.execute(
                    select(AnalysisStatistics).where(
                        AnalysisStatistics.analysis_id == str(analysis_id)
                    )
                )
                .mappings()
                .one_or_none()
            )
            if statistics is None:
                raise PersistenceDataError("El analisis almacenado no tiene estadisticas.")
            groups = (
                connection.execute(
                    select(IssueGroup)
                    .where(IssueGroup.analysis_id == str(analysis_id))
                    .order_by(IssueGroup.id)
                )
                .mappings()
                .all()
            )
            context = (
                connection.execute(
                    select(AnalysisContext).where(AnalysisContext.analysis_id == str(analysis_id))
                )
                .mappings()
                .one_or_none()
            )
            warnings = (
                connection.execute(
                    select(AnalysisWarning)
                    .where(AnalysisWarning.analysis_id == str(analysis_id))
                    .order_by(AnalysisWarning.id)
                )
                .mappings()
                .all()
            )
            return AnalysisSnapshot.model_validate_json(
                _json(
                    {
                        "metadata": _metadata(row),
                        "statistics": _statistics(statistics),
                        "groups": _groups(connection, groups, analysis_id=analysis_id),
                        "context": None if context is None else dict(context),
                        "warnings": [dict(warning) for warning in warnings],
                    }
                )
            )

    def get_diagnosis(self, analysis_id: UUID) -> StoredDiagnosis | None:
        with self._transaction() as connection:
            statement = select(AIDiagnosis).where(AIDiagnosis.analysis_id == str(analysis_id))
            if self._owner_id is not None:
                statement = statement.join(Analysis, Analysis.id == AIDiagnosis.analysis_id).where(
                    *self._owned()
                )
            row = connection.execute(statement).mappings().one_or_none()
            if row is None:
                return None
            return _stored_diagnosis(row)

    def begin_diagnosis(
        self, analysis_id: UUID, *, force: bool = False, requested_at: datetime
    ) -> DiagnosisClaim | StoredDiagnosis | None:
        if requested_at.utcoffset() is None:
            raise PersistenceDataError("El inicio del diagnostico requiere zona horaria.")
        requested_at = requested_at.astimezone(UTC)
        stamp = _stamp(requested_at)
        context_exists = (
            select(AnalysisContext.analysis_id)
            .where(AnalysisContext.analysis_id == str(analysis_id))
            .exists()
        )
        statement = (
            sqlite_insert(AIDiagnosis)
            .from_select(
                ["analysis_id", "status", "used_context", "requested_at", "updated_at"],
                select(
                    Analysis.id,
                    literal("IN_PROGRESS"),
                    context_exists,
                    literal(stamp),
                    literal(stamp),
                ).where(Analysis.id == str(analysis_id), *self._owned()),
            )
            .on_conflict_do_nothing(index_elements=["analysis_id"])
            .returning(AIDiagnosis.analysis_id)
        )
        with self._transaction() as connection:
            inserted = connection.execute(statement).scalar_one_or_none()
            row = (
                connection.execute(
                    select(AIDiagnosis)
                    .join(Analysis, Analysis.id == AIDiagnosis.analysis_id)
                    .where(Analysis.id == str(analysis_id), *self._owned())
                )
                .mappings()
                .one_or_none()
            )
            if row is None:
                return None
            if inserted is None:
                if row["status"] == "IN_PROGRESS":
                    raise DiagnosisInProgressError("Hay un diagnostico en curso para el analisis.")
                if row["status"] == "COMPLETED" and not force:
                    return _stored_diagnosis(row)
                previous = datetime.fromisoformat(row["requested_at"])
                if previous.utcoffset() is None:
                    raise PersistenceDataError("El intento almacenado requiere zona horaria.")
                requested_at = max(
                    requested_at, previous.astimezone(UTC) + timedelta(microseconds=1)
                )
                connection.execute(
                    update(AIDiagnosis)
                    .where(AIDiagnosis.analysis_id == str(analysis_id))
                    .values(
                        status="IN_PROGRESS",
                        requested_at=_stamp(requested_at),
                        updated_at=_stamp(requested_at),
                        provider=None,
                        model_name=None,
                        result_json=None,
                        generated_at=None,
                        last_error_code=None,
                        used_context=int(connection.scalar(select(context_exists)) or 0),
                        diagnosis_schema_version=1,
                    )
                )
            return DiagnosisClaim(
                analysis_id=analysis_id,
                requested_at=requested_at,
                used_context=bool(connection.scalar(select(context_exists))),
            )

    def _finish_diagnosis(self, claim: DiagnosisClaim, values: dict[str, object]) -> bool:
        owned_analysis = (
            select(Analysis.id)
            .where(Analysis.id == str(claim.analysis_id), *self._owned())
            .exists()
        )
        with self._transaction() as connection:
            changed = connection.execute(
                update(AIDiagnosis)
                .where(
                    AIDiagnosis.analysis_id == str(claim.analysis_id),
                    AIDiagnosis.status == "IN_PROGRESS",
                    AIDiagnosis.requested_at == _stamp(claim.requested_at),
                    owned_analysis,
                )
                .values(**values)
                .returning(AIDiagnosis.analysis_id)
            ).scalar_one_or_none()
            return changed is not None

    def complete_diagnosis(self, claim: DiagnosisClaim, diagnosis: StoredDiagnosis) -> bool:
        if (
            diagnosis.status != "COMPLETED"
            or diagnosis.result is None
            or diagnosis.generated_at is None
            or diagnosis.generated_at.utcoffset() is None
            or diagnosis.used_context != claim.used_context
            or not diagnosis.provider
            or not diagnosis.model
            or diagnosis.last_error_code is not None
        ):
            raise PersistenceDataError("El diagnostico no satisface la finalizacion.")
        try:
            result_json = _json(diagnosis.result)
        except (ValueError, TypeError):
            raise PersistenceDataError("El resultado no es JSON valido.") from None
        return self._finish_diagnosis(
            claim,
            {
                "status": "COMPLETED",
                "provider": diagnosis.provider,
                "model_name": diagnosis.model,
                "result_json": result_json,
                "generated_at": _stamp(diagnosis.generated_at.astimezone(UTC)),
                "updated_at": _stamp(
                    max(diagnosis.generated_at.astimezone(UTC), claim.requested_at)
                ),
                "last_error_code": None,
                "diagnosis_schema_version": 1,
            },
        )

    def fail_diagnosis(
        self, claim: DiagnosisClaim, *, error_code: str, updated_at: datetime
    ) -> bool:
        if (
            error_code
            not in {
                ErrorCode.AI_NOT_CONFIGURED,
                ErrorCode.AI_PROVIDER_UNAVAILABLE,
                ErrorCode.AI_INVALID_RESPONSE,
                ErrorCode.AI_TIMEOUT,
                ErrorCode.PERSISTENCE_ERROR,
                ErrorCode.INTERNAL_ERROR,
            }
            or updated_at.utcoffset() is None
        ):
            raise PersistenceDataError("El fallo no satisface el contrato de diagnostico.")
        return self._finish_diagnosis(
            claim,
            {
                "status": "FAILED",
                "provider": None,
                "model_name": None,
                "result_json": None,
                "generated_at": None,
                "last_error_code": error_code,
                "updated_at": _stamp(max(updated_at.astimezone(UTC), claim.requested_at)),
            },
        )

    def list_analyses(self, query: AnalysisQuery) -> Page[AnalysisSummary]:
        filters: list[ColumnElement[bool]] = list(self._owned())
        if query.application is not None:
            filters.append(
                func.instr(
                    func.unicode_casefold(Analysis.application_name), query.application.casefold()
                )
                > 0
            )
        if query.detected_format is not None:
            filters.append(Analysis.detected_format == query.detected_format.value)
        if query.status is not None:
            filters.append(Analysis.processing_status == query.status)
        if query.created_from is not None:
            filters.append(Analysis.created_at >= _stamp(query.created_from))
        if query.created_to is not None:
            filters.append(Analysis.created_at <= _stamp(query.created_to))
        order = (
            Analysis.created_at.asc()
            if query.sort == "created_at_asc"
            else Analysis.created_at.desc()
        )
        context_exists = (
            select(AnalysisContext.analysis_id)
            .where(AnalysisContext.analysis_id == Analysis.id)
            .exists()
        )
        statement = (
            select(
                *self._columns(),
                AnalysisStatistics,
                context_exists.label("context_provided"),
                AIDiagnosis.status.label("diagnosis_status"),
            )
            .outerjoin(AnalysisStatistics, AnalysisStatistics.analysis_id == Analysis.id)
            .outerjoin(AIDiagnosis, AIDiagnosis.analysis_id == Analysis.id)
            .where(*filters)
            .order_by(order, Analysis.id)
            .limit(query.page_size)
            .offset((query.page - 1) * query.page_size)
        )
        with self._transaction() as connection:
            total = connection.scalar(select(func.count()).select_from(Analysis).where(*filters))
            if (query.page - 1) * query.page_size >= (total or 0):
                return Page[AnalysisSummary](
                    items=(), total=total or 0, page=query.page, page_size=query.page_size
                )
            items = []
            for row in connection.execute(statement).mappings():
                metadata = AnalysisMetadata.model_validate_json(_json(_metadata(row)))
                statistics = SnapshotStatistics.model_validate_json(_json(_statistics(row)))
                items.append(
                    AnalysisSummary(
                        id=metadata.id,
                        application=metadata.application_name,
                        filename=metadata.original_filename,
                        format=metadata.detected_format,
                        status=metadata.processing_status,
                        created_at=metadata.created_at,
                        total_events=statistics.total_events,
                        error_count=statistics.severity_counts.ERROR
                        + statistics.severity_counts.CRITICAL,
                        warning_count=statistics.severity_counts.WARN,
                        unique_issue_groups=statistics.unique_issue_groups,
                        context_provided=row["context_provided"],
                        diagnosis_status=row["diagnosis_status"] or "NOT_REQUESTED",
                    )
                )
            return Page[AnalysisSummary](
                items=tuple(items), total=total or 0, page=query.page, page_size=query.page_size
            )

    def list_groups(self, analysis_id: UUID, query: GroupQuery) -> Page[SnapshotGroup] | None:
        filters: list[ColumnElement[bool]] = [IssueGroup.analysis_id == str(analysis_id)]
        if query.severity is not None:
            filters.append(IssueGroup.severity == query.severity.value)
        if query.exception_type is not None:
            filters.append(
                func.unicode_casefold(IssueGroup.exception_type) == query.exception_type.casefold()
            )
        ordering: tuple[ColumnElement[bool] | ColumnElement[str | None] | ColumnElement[int], ...]
        if query.sort == "first_seen_asc":
            ordering = (IssueGroup.first_seen.is_(None), IssueGroup.first_seen.asc())
        elif query.sort == "last_seen_desc":
            ordering = (IssueGroup.last_seen.is_(None), IssueGroup.last_seen.desc())
        else:
            ordering = (IssueGroup.occurrences.desc(),)
        with self._transaction() as connection:
            if (
                connection.scalar(
                    select(Analysis.id).where(Analysis.id == str(analysis_id), *self._owned())
                )
                is None
            ):
                return None
            total = connection.scalar(select(func.count()).select_from(IssueGroup).where(*filters))
            if (query.page - 1) * query.page_size >= (total or 0):
                return Page[SnapshotGroup](
                    items=(), total=total or 0, page=query.page, page_size=query.page_size
                )
            rows = (
                connection.execute(
                    select(IssueGroup)
                    .where(*filters)
                    .order_by(*ordering, IssueGroup.id)
                    .limit(query.page_size)
                    .offset((query.page - 1) * query.page_size)
                )
                .mappings()
                .all()
            )
            groups = tuple(
                SnapshotGroup.model_validate_json(_json(group))
                for group in _groups(connection, rows)
            )
            return Page[SnapshotGroup](
                items=groups, total=total or 0, page=query.page, page_size=query.page_size
            )

    def delete(self, analysis_id: UUID) -> bool:
        with self._transaction() as connection:
            diagnosis = select(AIDiagnosis.status).where(
                AIDiagnosis.analysis_id == str(analysis_id)
            )
            if self._owner_id is not None:
                diagnosis = diagnosis.join(Analysis, Analysis.id == AIDiagnosis.analysis_id).where(
                    *self._owned()
                )
            if connection.scalar(diagnosis) == "IN_PROGRESS":
                raise DiagnosisInProgressError("Hay un diagnostico en curso para el analisis.")
            deleted = connection.execute(
                delete(Analysis)
                .where(Analysis.id == str(analysis_id), *self._owned())
                .returning(Analysis.id)
            ).scalar_one_or_none()
            return deleted is not None
