"""C6 sobre migraciones reales, sin bases personales ni servicios externos."""

import hashlib
from collections.abc import Iterator
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import delete, event, func, select, update
from sqlalchemy.engine import URL, Connection, Engine

from app.db.engine import create_sqlite_engine
from app.db.models import AnalysisStatistics, Base
from app.db.repository import SQLitePersistenceGateway
from app.domain.events import DetectedFormat, Severity, TemporalQuality
from app.domain.groups import FingerprintKey, GroupFingerprint
from app.domain.persistence import (
    AnalysisQuery,
    GroupQuery,
    PersistenceConflictError,
    PersistenceDataError,
    PersistenceError,
    PersistenceGateway,
)
from app.domain.snapshots import AnalysisSnapshot
from tests.contract.test_analysis_snapshot_contract import snapshot_data


def _rich_snapshot() -> AnalysisSnapshot:
    data = snapshot_data()
    instant = data["metadata"]["created_at"]
    data["metadata"]["processing_status"] = "COMPLETED_WITH_WARNINGS"
    data["statistics"]["unparsed_lines"] = 1
    markdown = "# Demo\npassword=[REDACTED_SECRET]"
    data["context"] = {
        "analysis_id": data["metadata"]["id"],
        "original_filename": "demo.md",
        "sanitized_markdown": markdown,
        "sanitized_sha256": hashlib.sha256(markdown.encode()).hexdigest(),
        "original_size_bytes": 30,
        "sanitizer_version": "1.0",
        "created_at": instant,
    }
    data["warnings"] = (
        {
            "id": uuid4(),
            "analysis_id": data["metadata"]["id"],
            "code": "UNPARSED_LINES",
            "message": "Una linea no interpretada",
            "affected_lines": 1,
            "created_at": instant,
        },
    )
    data["statistics"]["http_summary"] = {
        "total_requests": 2,
        "status_classes": {"1xx": 0, "2xx": 1, "3xx": 0, "4xx": 0, "5xx": 1},
        "top_error_routes": ({"method": "GET", "path": "/demo", "status": 500, "count": 1},),
    }
    data["statistics"]["timeline"] = {
        "bucket_minutes": 15,
        "timezone_mode": "UTC",
        "points": ({"start": instant, "events": 2, "issues": 1},),
    }
    return AnalysisSnapshot.model_validate(data)


def _grouped_snapshot() -> AnalysisSnapshot:
    data = snapshot_data()
    original = data["groups"][0]
    instant = data["statistics"]["first_event_at"]
    groups = []
    for index, occurrences in enumerate((5, 3, 3, 2, 2)):
        group = deepcopy(original)
        group["id"] = uuid4()
        group["normalized_message"] = f"Fallo {index}"
        group["fingerprint"] = GroupFingerprint.from_key(
            FingerprintKey(
                detected_format=DetectedFormat.SPRING_BOOT,
                severity=Severity.ERROR,
                normalized_message=group["normalized_message"],
            )
        )
        group["occurrences"] = occurrences
        group["first_seen"] = (
            None if index in (0, 4) else instant + timedelta(minutes=min(index, 2))
        )
        group["last_seen"] = group["first_seen"]
        group["exception_type"] = (
            "o.demo.Excepcion\u00d1" if index < 3 else "o.otro.Excepcion\u00d1"
        )
        group["samples"] = tuple(
            {
                **group["samples"][0],
                "id": uuid4(),
                "issue_group_id": group["id"],
                "sample_order": order,
            }
            for order in ((3, 1, 2) if index == 0 else (1,))
        )
        groups.append(group)
    data["groups"] = tuple(groups)
    data["statistics"].update(
        total_lines=15,
        total_events=15,
        issue_events=15,
        unique_issue_groups=5,
        last_event_at=instant + timedelta(minutes=3),
    )
    data["statistics"]["severity_counts"].update(INFO=0, ERROR=15)
    return AnalysisSnapshot.model_validate(data)


@pytest.fixture
def repository_engine(tmp_path: Path) -> Iterator[Engine]:
    engine = create_sqlite_engine(
        URL.create("sqlite+pysqlite", database=str(tmp_path / "repository.db"))
    )
    config = Config(str(Path(__file__).resolve().parents[2] / "alembic.ini"))
    try:
        with engine.begin() as connection:
            config.attributes["connection"] = connection
            command.upgrade(config, "head")
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def gateway(repository_engine: Engine) -> SQLitePersistenceGateway:
    return SQLitePersistenceGateway(repository_engine)


def test_snapshot_round_trip_and_missing_analysis(gateway: SQLitePersistenceGateway) -> None:
    assert isinstance(gateway, PersistenceGateway)
    snapshot = AnalysisSnapshot.model_validate(snapshot_data())
    assert gateway.get(snapshot.metadata.id) is None
    gateway.save(snapshot)
    assert gateway.get(snapshot.metadata.id) == snapshot
    history = gateway.list_analyses(AnalysisQuery())
    assert history.total == 1 and history.items[0].error_count == 1
    assert history.items[0].diagnosis_status == "NOT_REQUESTED"
    groups = gateway.list_groups(snapshot.metadata.id, GroupQuery())
    assert groups is not None and groups.items == snapshot.groups
    assert gateway.list_groups(uuid4(), GroupQuery()) is None


def test_duplicate_snapshot_does_not_overwrite(gateway: SQLitePersistenceGateway) -> None:
    snapshot = AnalysisSnapshot.model_validate(snapshot_data())
    gateway.save(snapshot)
    with pytest.raises(PersistenceConflictError):
        gateway.save(snapshot)
    assert gateway.get(snapshot.metadata.id) == snapshot
    assert gateway.list_analyses(AnalysisQuery()).total == 1


def test_late_branch_failure_rolls_back_every_new_row(
    gateway: SQLitePersistenceGateway, repository_engine: Engine
) -> None:
    first = AnalysisSnapshot.model_validate(snapshot_data())
    gateway.save(first)
    data = snapshot_data()
    data["groups"][0]["samples"][0]["id"] = first.groups[0].samples[0].id
    second = AnalysisSnapshot.model_validate(data)
    with pytest.raises(PersistenceConflictError):
        gateway.save(second)
    assert gateway.get(second.metadata.id) is None
    assert gateway.get(first.metadata.id) == first
    with repository_engine.connect() as connection:
        for table in Base.metadata.tables.values():
            count = connection.scalar(select(func.count()).select_from(table))
            assert count == (
                1
                if table.name
                in {"analyses", "analysis_statistics", "issue_groups", "issue_samples"}
                else 0
            )


def test_delete_is_atomic_and_idempotent(gateway: SQLitePersistenceGateway) -> None:
    snapshot = AnalysisSnapshot.model_validate(snapshot_data())
    gateway.save(snapshot)
    assert gateway.delete(snapshot.metadata.id)
    assert gateway.get(snapshot.metadata.id) is None
    assert not gateway.delete(snapshot.metadata.id)


def test_context_warnings_http_aliases_and_timeline_round_trip(
    gateway: SQLitePersistenceGateway,
) -> None:
    snapshot = _rich_snapshot()
    gateway.save(snapshot)
    assert gateway.get(snapshot.metadata.id) == snapshot
    summary = gateway.list_analyses(AnalysisQuery()).items[0]
    assert summary.context_provided
    assert summary.status == "COMPLETED_WITH_WARNINGS"
    assert "sanitized_markdown" not in summary.model_dump_json()
    assert "original_sha256" not in summary.model_dump_json()


@pytest.mark.parametrize(
    "quality",
    [TemporalQuality.ZONED, TemporalQuality.UNZONED, TemporalQuality.MIXED, TemporalQuality.NONE],
)
def test_round_trip_preserves_time_nature(
    gateway: SQLitePersistenceGateway, quality: TemporalQuality
) -> None:
    data = snapshot_data()
    data["statistics"]["temporal_quality"] = quality
    instant = data["statistics"]["first_event_at"]
    observed = (
        None
        if quality in {TemporalQuality.NONE, TemporalQuality.MIXED}
        else instant.replace(tzinfo=None)
        if quality is TemporalQuality.UNZONED
        else instant
    )
    data["statistics"].update(first_event_at=observed, last_event_at=observed)
    data["groups"][0].update(first_seen=observed, last_seen=observed)
    data["groups"][0]["samples"][0]["occurred_at"] = observed
    if observed is not None:
        data["statistics"]["timeline"] = {
            "bucket_minutes": 15,
            "timezone_mode": "LOCAL" if quality is TemporalQuality.UNZONED else "UTC",
            "points": ({"start": observed, "events": 2, "issues": 1},),
        }
    snapshot = AnalysisSnapshot.model_validate(data)
    gateway.save(snapshot)
    assert gateway.get(snapshot.metadata.id) == snapshot


def test_warning_collision_rolls_back_context_groups_and_statistics(
    gateway: SQLitePersistenceGateway,
) -> None:
    first = _rich_snapshot()
    gateway.save(first)
    second = _rich_snapshot()
    warning = second.warnings[0].model_copy(update={"id": first.warnings[0].id})
    second = second.model_copy(update={"warnings": (warning,)})
    with pytest.raises(PersistenceConflictError):
        gateway.save(second)
    assert gateway.get(second.metadata.id) is None
    assert gateway.get(first.metadata.id) == first
    assert gateway.list_analyses(AnalysisQuery()).total == 1


def test_revalidation_rejects_bypassed_c4_before_writing(gateway: SQLitePersistenceGateway) -> None:
    snapshot = _rich_snapshot()
    invalid = snapshot.model_copy(
        update={"statistics": snapshot.statistics.model_copy(update={"total_events": 1000})}
    )
    with pytest.raises(PersistenceDataError, match="contrato C4"):
        gateway.save(invalid)
    assert gateway.list_analyses(AnalysisQuery()).total == 0


def test_history_filters_are_partial_unicode_safe_and_inclusive(
    gateway: SQLitePersistenceGateway,
) -> None:
    instant = datetime(2026, 11, 9, 12, tzinfo=UTC)
    snapshots = []
    for index, application in enumerate(("API-\u00d1", "api-\u00f1", "api-\u00f1-extra")):
        data = snapshot_data()
        created = instant + timedelta(microseconds=index)
        data["metadata"].update(
            application_name=application, created_at=created, completed_at=created
        )
        snapshot = AnalysisSnapshot.model_validate(data)
        snapshots.append(snapshot)
        gateway.save(snapshot)
    filtered = gateway.list_analyses(
        AnalysisQuery(
            application="aPi-\u00f1",
            detected_format=DetectedFormat.SPRING_BOOT,
            status="COMPLETED",
            created_from=instant,
            created_to=instant + timedelta(microseconds=1),
            sort="created_at_asc",
        )
    )
    assert [item.id for item in filtered.items] == [item.metadata.id for item in snapshots[:2]]
    partial = gateway.list_analyses(AnalysisQuery(application="ñ-extra"))
    assert [item.id for item in partial.items] == [snapshots[2].metadata.id]
    assert gateway.list_analyses(AnalysisQuery(application="%' OR 1=1 --")).total == 0
    assert (
        gateway.list_analyses(AnalysisQuery(detected_format=DetectedFormat.NGINX_ACCESS)).total == 0
    )
    assert gateway.list_analyses(AnalysisQuery(status="COMPLETED_WITH_WARNINGS")).total == 0
    assert [item.id for item in gateway.list_analyses(AnalysisQuery()).items] == [
        item.metadata.id for item in reversed(snapshots)
    ]


def test_history_pagination_uses_stable_id_ties(gateway: SQLitePersistenceGateway) -> None:
    snapshots = [AnalysisSnapshot.model_validate(snapshot_data()) for _ in range(5)]
    for snapshot in snapshots:
        gateway.save(snapshot)
    expected = sorted(item.metadata.id for item in snapshots)
    pages = [
        gateway.list_analyses(AnalysisQuery(page=index, page_size=2)) for index in (1, 2, 3, 4)
    ]
    assert [item.id for page in pages for item in page.items] == expected
    assert [page.total for page in pages] == [5, 5, 5, 5]
    assert [page.has_next for page in pages] == [True, True, False, False]
    assert all(page.total_pages == 3 for page in pages)


@pytest.mark.parametrize("sort", ["occurrences_desc", "first_seen_asc", "last_seen_desc"])
def test_group_sorts_pagination_nulls_and_samples(
    gateway: SQLitePersistenceGateway, sort: str
) -> None:
    snapshot = _grouped_snapshot()
    gateway.save(snapshot)
    pages = [
        gateway.list_groups(
            snapshot.metadata.id,
            GroupQuery.model_validate({"sort": sort, "page": index, "page_size": 2}),
        )
        for index in (1, 2, 3)
    ]
    assert all(page is not None for page in pages)
    actual = [group for page in pages if page is not None for group in page.items]
    if sort == "occurrences_desc":
        expected = sorted(snapshot.groups, key=lambda group: (-group.occurrences, str(group.id)))
    else:
        dated = sorted(
            (group for group in snapshot.groups if group.first_seen is not None),
            key=lambda group: str(group.id),
        )
        dated.sort(
            key=lambda group: group.first_seen or datetime.min.replace(tzinfo=UTC),
            reverse=sort == "last_seen_desc",
        )
        undated = sorted(
            (group for group in snapshot.groups if group.first_seen is None),
            key=lambda group: str(group.id),
        )
        expected = [*dated, *undated]
    assert [group.id for group in actual] == [group.id for group in expected]
    assert all(len(group.samples) == (3 if group.occurrences == 5 else 1) for group in actual)
    assert all(
        list(group.samples) == sorted(group.samples, key=lambda sample: sample.sample_order)
        for group in actual
    )
    assert all(page.total == 5 for page in pages if page is not None)


def test_group_filters_use_full_exception_and_do_not_mix_analyses(
    gateway: SQLitePersistenceGateway,
) -> None:
    first, second = _grouped_snapshot(), _grouped_snapshot()
    gateway.save(first)
    gateway.save(second)
    page = gateway.list_groups(
        first.metadata.id,
        GroupQuery(exception_type="O.DEMO.EXCEPCION\u00f1", severity=Severity.ERROR),
    )
    assert page is not None and page.total == 3
    assert all(group.analysis_id == first.metadata.id for group in page.items)
    for query in (
        GroupQuery(exception_type="Excepcion\u00f1"),
        GroupQuery(exception_type="%' OR 1=1 --"),
        GroupQuery(severity=Severity.WARN),
    ):
        empty = gateway.list_groups(first.metadata.id, query)
        assert empty is not None and empty.items == () and empty.total == 0


@pytest.mark.parametrize("status", ["IN_PROGRESS", "COMPLETED", "FAILED"])
def test_history_reads_diagnosis_without_modifying_snapshot(
    gateway: SQLitePersistenceGateway, repository_engine: Engine, status: str
) -> None:
    snapshot = _rich_snapshot()
    gateway.save(snapshot)
    instant = snapshot.metadata.created_at.isoformat()
    with repository_engine.begin() as connection:
        connection.execute(
            Base.metadata.tables["ai_diagnoses"].insert(),
            {
                "analysis_id": str(snapshot.metadata.id),
                "status": status,
                "requested_at": instant,
                "updated_at": instant,
                "generated_at": instant if status == "COMPLETED" else None,
                "result_json": "{}" if status == "COMPLETED" else None,
            },
        )
    assert gateway.list_analyses(AnalysisQuery()).items[0].diagnosis_status == status
    assert gateway.get(snapshot.metadata.id) == snapshot
    diagnosis = gateway.get_diagnosis(snapshot.metadata.id)
    assert diagnosis is not None and diagnosis.status == status
    assert diagnosis.result == ({} if status == "COMPLETED" else None)
    if status == "IN_PROGRESS":
        from app.domain.persistence import DiagnosisInProgressError

        with pytest.raises(DiagnosisInProgressError):
            gateway.delete(snapshot.metadata.id)
        assert gateway.get(snapshot.metadata.id) == snapshot
        with repository_engine.begin() as connection:
            connection.execute(
                Base.metadata.tables["ai_diagnoses"].update().values(status="FAILED")
            )
    other = AnalysisSnapshot.model_validate(snapshot_data())
    gateway.save(other)
    assert gateway.get_diagnosis(other.metadata.id) is None
    assert gateway.delete(snapshot.metadata.id)
    assert gateway.get(snapshot.metadata.id) is None
    assert gateway.get_diagnosis(snapshot.metadata.id) is None
    assert gateway.get(other.metadata.id) == other
    with repository_engine.connect() as connection:
        for table in Base.metadata.tables.values():
            expected = (
                1
                if table.name
                in {"analyses", "analysis_statistics", "issue_groups", "issue_samples"}
                else 0
            )
            assert connection.scalar(select(func.count()).select_from(table)) == expected


@pytest.mark.parametrize("corruption", ["json", "statistics", "context"])
def test_corrupt_rows_raise_safe_errors(
    gateway: SQLitePersistenceGateway, repository_engine: Engine, corruption: str
) -> None:
    snapshot = _rich_snapshot()
    gateway.save(snapshot)
    with repository_engine.begin() as connection:
        if corruption == "json":
            connection.execute(
                update(AnalysisStatistics).values(severity_counts_json="dato corrupto")
            )
        elif corruption == "statistics":
            connection.execute(delete(AnalysisStatistics))
        else:
            connection.execute(
                Base.metadata.tables["analysis_contexts"]
                .update()
                .values(sanitized_markdown="Contexto alterado")
            )
    with pytest.raises(PersistenceDataError) as error:
        gateway.get(snapshot.metadata.id)
    assert "dato corrupto" not in str(error.value) and "Contexto alterado" not in str(error.value)
    if corruption != "context":
        with pytest.raises(PersistenceDataError):
            gateway.list_analyses(AnalysisQuery())


def test_failed_delete_rolls_back_cascades_and_hides_driver_message(
    gateway: SQLitePersistenceGateway, repository_engine: Engine
) -> None:
    snapshot = _rich_snapshot()
    gateway.save(snapshot)
    with repository_engine.begin() as connection:
        connection.exec_driver_sql(
            "CREATE TRIGGER fail_delete AFTER DELETE ON analyses "
            "BEGIN SELECT RAISE(ABORT, 'fallo sintetico privado'); END"
        )
    with pytest.raises(PersistenceError) as error:
        gateway.delete(snapshot.metadata.id)
    assert "fallo sintetico privado" not in str(error.value)
    assert gateway.get(snapshot.metadata.id) == snapshot


def test_missing_schema_is_a_safe_storage_error(tmp_path: Path) -> None:
    engine = create_sqlite_engine(URL.create("sqlite", database=str(tmp_path / "empty.db")))
    try:
        with pytest.raises(PersistenceError) as error:
            SQLitePersistenceGateway(engine).get(uuid4())
        assert "SELECT" not in str(error.value) and "no such table" not in str(error.value)
    finally:
        engine.dispose()


def test_reads_are_batched_without_n_plus_one(
    gateway: SQLitePersistenceGateway, repository_engine: Engine
) -> None:
    snapshot = _grouped_snapshot()
    gateway.save(snapshot)
    statements: list[str] = []

    def record(
        connection: Connection,
        cursor: object,
        statement: str,
        parameters: object,
        context: object,
        executemany: bool,
    ) -> None:
        if statement.lstrip().upper().startswith("SELECT"):
            statements.append(statement)

    event.listen(repository_engine, "before_cursor_execute", record)
    try:
        gateway.list_analyses(AnalysisQuery())
        assert len(statements) == 2
        statements.clear()
        gateway.list_groups(snapshot.metadata.id, GroupQuery())
        assert len(statements) == 4
        statements.clear()
        gateway.get(snapshot.metadata.id)
        assert len(statements) == 6
    finally:
        event.remove(repository_engine, "before_cursor_execute", record)


def test_analysis_without_issues_has_an_empty_page(gateway: SQLitePersistenceGateway) -> None:
    data = snapshot_data()
    data["groups"] = ()
    data["statistics"].update(issue_events=0, unique_issue_groups=0)
    data["statistics"]["severity_counts"].update(INFO=2, ERROR=0)
    snapshot = AnalysisSnapshot.model_validate(data)
    gateway.save(snapshot)
    assert gateway.get(snapshot.metadata.id) == snapshot
    page = gateway.list_groups(snapshot.metadata.id, GroupQuery())
    assert page is not None and page.total == 0 and page.items == ()
    assert page.total_pages == 0 and not page.has_next


def test_warning_and_critical_counts_match_history(gateway: SQLitePersistenceGateway) -> None:
    data = snapshot_data()
    group = deepcopy(data["groups"][0])
    group.update(id=uuid4(), severity=Severity.CRITICAL, samples=())
    group["fingerprint"] = GroupFingerprint.from_key(
        FingerprintKey(
            detected_format=DetectedFormat.SPRING_BOOT,
            severity=Severity.CRITICAL,
            normalized_message="Fallo critico",
        )
    )
    data["groups"][0]["severity"] = Severity.WARN
    data["groups"] = (*data["groups"], group)
    data["statistics"].update(issue_events=2, unique_issue_groups=2)
    data["statistics"]["severity_counts"].update(INFO=0, ERROR=0, WARN=1, CRITICAL=1)
    snapshot = AnalysisSnapshot.model_validate(data)
    gateway.save(snapshot)
    summary = gateway.list_analyses(AnalysisQuery()).items[0]
    assert summary.error_count == 1 and summary.warning_count == 1
    for severity in (Severity.WARN, Severity.CRITICAL):
        page = gateway.list_groups(snapshot.metadata.id, GroupQuery(severity=severity))
        assert page is not None and page.total == 1 and page.items[0].severity == severity


def test_invalid_stored_group_is_not_returned(
    gateway: SQLitePersistenceGateway, repository_engine: Engine
) -> None:
    snapshot = AnalysisSnapshot.model_validate(snapshot_data())
    gateway.save(snapshot)
    with repository_engine.begin() as connection:
        connection.execute(
            Base.metadata.tables["issue_groups"].update().values(fingerprint="g" * 64)
        )
    with pytest.raises(PersistenceDataError):
        gateway.list_groups(snapshot.metadata.id, GroupQuery())
