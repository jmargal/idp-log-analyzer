"""Integridad de SQLite y migraciones, siempre sobre bases temporales sinteticas."""

import json
import os
import sqlite3
import subprocess
import sys
from collections.abc import Iterator
from contextlib import closing
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy import delete, func, inspect, select
from sqlalchemy.engine import URL, Connection, Engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.engine import create_sqlite_engine
from app.db.models import Analysis, Base, IssueGroup

ROOT = Path(__file__).resolve().parents[2]
TABLES = {
    "analyses",
    "analysis_statistics",
    "analysis_contexts",
    "issue_groups",
    "issue_samples",
    "analysis_warnings",
    "ai_diagnoses",
}
ACCOUNT_TABLES = {"users", "user_sessions", "user_applications", "user_contexts"}
INSERT_ORDER = (
    "analyses",
    "analysis_statistics",
    "analysis_contexts",
    "issue_groups",
    "issue_samples",
    "analysis_warnings",
    "ai_diagnoses",
)
ANALYSIS_ID = "00000000-0000-4000-8000-000000000001"
GROUP_ID = "00000000-0000-4000-8000-000000000002"
CREATED_AT = "2026-11-09T12:00:00Z"


def _row_values(
    table: str, *, analysis_id: str = ANALYSIS_ID, group_id: str = GROUP_ID
) -> dict[str, object]:
    rows: dict[str, dict[str, object]] = {
        "analyses": {
            "id": analysis_id,
            "original_filename": "demo.log",
            "original_sha256": "a" * 64,
            "file_size_bytes": 100,
            "requested_format": "AUTO",
            "detected_format": "JSON_LINES",
            "processing_status": "COMPLETED",
            "parser_version": "1.0",
            "created_at": CREATED_AT,
            "completed_at": CREATED_AT,
        },
        "analysis_statistics": {
            "analysis_id": analysis_id,
            "total_lines": 1,
            "total_events": 1,
            "unparsed_lines": 0,
            "issue_events": 1,
            "unique_issue_groups": 1,
            "severity_counts_json": json.dumps(
                {
                    "TRACE": 0,
                    "DEBUG": 0,
                    "INFO": 0,
                    "WARN": 0,
                    "ERROR": 1,
                    "CRITICAL": 0,
                    "UNKNOWN": 0,
                }
            ),
            "temporal_quality": "NONE",
        },
        "analysis_contexts": {
            "analysis_id": analysis_id,
            "original_filename": "contexto.md",
            "sanitized_markdown": "Contexto sintetico",
            "sanitized_sha256": "b" * 64,
            "original_size_bytes": 18,
            "sanitizer_version": "1.0",
            "created_at": CREATED_AT,
        },
        "issue_groups": {
            "id": group_id,
            "analysis_id": analysis_id,
            "fingerprint": "c" * 64,
            "fingerprint_version": "1.0",
            "severity": "ERROR",
            "normalized_message": "Fallo",
            "occurrences": 1,
            "created_at": CREATED_AT,
        },
        "issue_samples": {
            "id": str(uuid4()),
            "issue_group_id": group_id,
            "sample_order": 1,
            "line_start": 1,
            "line_end": 1,
            "sanitized_excerpt": "Fallo sintetico",
        },
        "analysis_warnings": {
            "id": str(uuid4()),
            "analysis_id": analysis_id,
            "code": "UNZONED_TIMESTAMPS",
            "message": "Fechas locales",
            "created_at": CREATED_AT,
        },
        "ai_diagnoses": {
            "analysis_id": analysis_id,
            "status": "IN_PROGRESS",
            "requested_at": CREATED_AT,
            "updated_at": CREATED_AT,
        },
    }
    return rows[table]


def _candidate_values(table: str) -> dict[str, object]:
    values = _row_values(table)
    if table == "analyses":
        values["id"] = str(uuid4())
    elif table == "issue_groups":
        values.update(id=str(uuid4()), fingerprint="d" * 64)
    return values


def _insert_graph(
    connection: Connection, *, analysis_id: str = ANALYSIS_ID, group_id: str = GROUP_ID
) -> None:
    for table in INSERT_ORDER:
        connection.execute(
            Base.metadata.tables[table].insert(),
            _row_values(table, analysis_id=analysis_id, group_id=group_id),
        )


def _schema_signature(connection: Connection, table: str) -> dict[str, object]:
    inspector = inspect(connection)
    primary_keys = set(inspector.get_pk_constraint(table)["constrained_columns"])
    indexes = {}
    for index in inspector.get_indexes(table):
        rows = connection.exec_driver_sql(
            'SELECT name, "desc" FROM pragma_index_xinfo(?) WHERE key = 1 ORDER BY seqno',
            (index["name"],),
        )
        indexes[index["name"]] = tuple(tuple(row) for row in rows)
    return {
        "columns": tuple(
            (
                column["name"],
                str(column["type"]),
                bool(column["nullable"] and column["name"] not in primary_keys),
                column["default"],
            )
            for column in inspector.get_columns(table)
        ),
        "primary_key": inspector.get_pk_constraint(table)["constrained_columns"],
        "checks": {
            " ".join(check["sqltext"].split()) for check in inspector.get_check_constraints(table)
        },
        "unique": {tuple(item["column_names"]) for item in inspector.get_unique_constraints(table)},
        "foreign_keys": {
            ((row[0],), row[1], (row[2],), row[3])
            for row in connection.exec_driver_sql(
                'SELECT "from", "table", "to", on_delete FROM pragma_foreign_key_list(?)',
                (table,),
            )
        },
        "indexes": indexes,
    }


def _migration_config(connection: Connection) -> Config:
    config = Config(str(ROOT / "alembic.ini"))
    config.attributes["connection"] = connection
    return config


@pytest.fixture
def sqlite_engine(tmp_path: Path) -> Iterator[Engine]:
    engine = create_sqlite_engine(URL.create("sqlite+pysqlite", database=str(tmp_path / "test.db")))
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def initial_engine(sqlite_engine: Engine) -> Engine:
    with sqlite_engine.begin() as connection:
        command.upgrade(_migration_config(connection), "0001_initial")
    return sqlite_engine


@pytest.fixture
def migrated_engine(sqlite_engine: Engine) -> Engine:
    with sqlite_engine.begin() as connection:
        command.upgrade(_migration_config(connection), "head")
    return sqlite_engine


@pytest.fixture
def reference_engine(tmp_path: Path) -> Iterator[Engine]:
    path = tmp_path / "reference.db"
    source = (ROOT / "docs/02-tecnico/ESQUEMA_SQL_REFERENCIA.md").read_text(encoding="utf-8")
    script = source.split("```sql", 1)[1].split("```", 1)[0]
    with closing(sqlite3.connect(path)) as reference:
        reference.executescript(script)
    engine = create_sqlite_engine(URL.create("sqlite+pysqlite", database=str(path)))
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def seeded_engine(migrated_engine: Engine) -> Engine:
    with migrated_engine.begin() as connection:
        for table in ("analyses", "issue_groups"):
            connection.execute(Base.metadata.tables[table].insert(), _row_values(table))
    return migrated_engine


@pytest.mark.parametrize("table", sorted(TABLES))
def test_schema_matches_the_sql_reference(
    initial_engine: Engine, reference_engine: Engine, table: str
) -> None:
    with initial_engine.connect() as actual, reference_engine.connect() as reference:
        assert _schema_signature(actual, table) == _schema_signature(reference, table)
        primary_keys = set(inspect(actual).get_pk_constraint(table)["constrained_columns"])
        for column in inspect(actual).get_columns(table):
            if column["name"] in primary_keys:
                assert column["nullable"] is False


def test_initial_upgrade_creates_only_the_contractual_tables(initial_engine: Engine) -> None:
    assert set(inspect(initial_engine).get_table_names()) == TABLES | {"alembic_version"}
    with initial_engine.connect() as connection:
        assert (
            connection.exec_driver_sql("SELECT version_num FROM alembic_version").scalar_one()
            == "0001_initial"
        )
        assert connection.exec_driver_sql("PRAGMA foreign_key_check").all() == []


def test_accounts_upgrade_creates_only_the_adr027_tables(migrated_engine: Engine) -> None:
    assert set(Base.metadata.tables) == TABLES | ACCOUNT_TABLES
    assert set(inspect(migrated_engine).get_table_names()) == TABLES | ACCOUNT_TABLES | {
        "alembic_version"
    }
    with migrated_engine.connect() as connection:
        assert (
            connection.exec_driver_sql("SELECT version_num FROM alembic_version").scalar_one()
            == "0003_generic_format"
        )
        assert connection.exec_driver_sql("PRAGMA foreign_key_check").all() == []


def test_orm_matches_the_migrated_schema(migrated_engine: Engine) -> None:
    with migrated_engine.connect() as connection:
        context = MigrationContext.configure(connection, opts={"compare_server_default": True})
        assert compare_metadata(context, Base.metadata) == []


@pytest.mark.parametrize("with_owner", [False, True])
def test_generic_migration_preserves_existing_graph_and_indexes(
    sqlite_engine: Engine, with_owner: bool
) -> None:
    with sqlite_engine.begin() as connection:
        command.upgrade(_migration_config(connection), "0002_accounts")
        _insert_graph(connection)
        if with_owner:
            owner_id = str(uuid4())
            connection.execute(
                Base.metadata.tables["users"].insert(),
                {
                    "id": owner_id,
                    "username": "propietario_sintetico",
                    "password_hash": "hash_sintetico_no_utilizable",
                    "created_at": CREATED_AT,
                    "is_active": 1,
                },
            )
            connection.execute(Base.metadata.tables["analyses"].update().values(owner_id=owner_id))
        account_rows = {
            name: connection.execute(select(Base.metadata.tables[name])).all()
            for name in ACCOUNT_TABLES
        }
        before = {
            name: connection.execute(select(Base.metadata.tables[name])).all()
            for name in INSERT_ORDER
        }
        signatures = {name: _schema_signature(connection, name) for name in INSERT_ORDER}
        command.upgrade(_migration_config(connection), "head")
        assert connection.exec_driver_sql("PRAGMA foreign_keys").scalar_one() == 1
        assert connection.exec_driver_sql("PRAGMA foreign_key_check").all() == []
        for name in INSERT_ORDER:
            assert connection.execute(select(Base.metadata.tables[name])).all() == before[name]
            current = _schema_signature(connection, name)
            if name == "analyses":
                current.pop("checks")
                expected = dict(signatures[name])
                expected.pop("checks")
                assert current == expected
            else:
                assert current == signatures[name]
        command.downgrade(_migration_config(connection), "0002_accounts")
        for name in INSERT_ORDER:
            assert connection.execute(select(Base.metadata.tables[name])).all() == before[name]
            assert _schema_signature(connection, name) == signatures[name]
        for name in ACCOUNT_TABLES:
            assert (
                connection.execute(select(Base.metadata.tables[name])).all() == account_rows[name]
            )


def test_generic_migration_accepts_formats_and_blocks_lossy_downgrade(
    migrated_engine: Engine,
) -> None:
    with migrated_engine.begin() as connection:
        for requested in ("AUTO", "GENERIC"):
            values = _candidate_values("analyses")
            values.update(requested_format=requested, detected_format="GENERIC")
            connection.execute(Base.metadata.tables["analyses"].insert(), values)
    with (
        pytest.raises(RuntimeError, match="No se puede retirar GENERIC"),
        migrated_engine.begin() as connection,
    ):
        command.downgrade(_migration_config(connection), "0002_accounts")
    with migrated_engine.connect() as connection:
        assert connection.scalar(select(func.count()).select_from(Analysis)) == 2
        assert connection.exec_driver_sql("PRAGMA foreign_key_check").all() == []


def test_upgrade_is_repeatable_and_downgrade_reversible(migrated_engine: Engine) -> None:
    with migrated_engine.begin() as connection:
        command.upgrade(_migration_config(connection), "head")
    with migrated_engine.begin() as connection:
        command.downgrade(_migration_config(connection), "base")
    assert inspect(migrated_engine).get_table_names() == ["alembic_version"]
    with migrated_engine.begin() as connection:
        command.upgrade(_migration_config(connection), "head")
    assert set(inspect(migrated_engine).get_table_names()) == TABLES | ACCOUNT_TABLES | {
        "alembic_version"
    }


@pytest.mark.parametrize(
    ("table", "overrides"),
    [
        ("analyses", {"id": "incorrecto"}),
        ("analyses", {"id": None}),
        ("analyses", {"application_name": ""}),
        ("analyses", {"application_name": "x" * 121}),
        ("analyses", {"original_filename": ""}),
        ("analyses", {"original_filename": "x" * 256}),
        ("analyses", {"original_sha256": "a" * 63}),
        ("analyses", {"file_size_bytes": 0}),
        ("analyses", {"file_size_bytes": 2097153}),
        ("analyses", {"requested_format": "JAVA"}),
        ("analyses", {"detected_format": "AUTO"}),
        ("analyses", {"processing_status": "FAILED"}),
        ("analyses", {"parser_version": None}),
        ("analyses", {"created_at": None}),
        ("analysis_statistics", {"total_lines": 0}),
        ("analysis_statistics", {"total_events": 0}),
        ("analysis_statistics", {"unparsed_lines": -1}),
        ("analysis_statistics", {"issue_events": -1}),
        ("analysis_statistics", {"unique_issue_groups": -1}),
        ("analysis_statistics", {"temporal_quality": "UNKNOWN"}),
        ("analysis_statistics", {"stats_schema_version": 0}),
        ("analysis_statistics", {"issue_events": 2}),
        ("analysis_statistics", {"unparsed_lines": 2}),
        ("analysis_statistics", {"severity_counts_json": None}),
        ("analysis_contexts", {"original_filename": ""}),
        ("analysis_contexts", {"original_filename": "x" * 256}),
        ("analysis_contexts", {"sanitized_markdown": ""}),
        ("analysis_contexts", {"sanitized_sha256": "a" * 63}),
        ("analysis_contexts", {"original_size_bytes": 0}),
        ("analysis_contexts", {"original_size_bytes": 20481}),
        ("issue_groups", {"id": "incorrecto"}),
        ("issue_groups", {"fingerprint": "a" * 63}),
        ("issue_groups", {"severity": "INFO"}),
        ("issue_groups", {"normalized_message": ""}),
        ("issue_groups", {"normalized_message": "x" * 1001}),
        ("issue_groups", {"exception_type": "x" * 201}),
        ("issue_groups", {"logger": "x" * 256}),
        ("issue_groups", {"http_path": "x" * 501}),
        ("issue_groups", {"http_status": 99}),
        ("issue_groups", {"http_status": 600}),
        ("issue_groups", {"occurrences": 0}),
        ("issue_samples", {"id": "incorrecto"}),
        ("issue_samples", {"sample_order": 0}),
        ("issue_samples", {"sample_order": 4}),
        ("issue_samples", {"line_start": 0}),
        ("issue_samples", {"line_end": 0}),
        ("issue_samples", {"sanitized_excerpt": ""}),
        ("issue_samples", {"sanitized_excerpt": "x" * 1201}),
        ("analysis_warnings", {"id": "incorrecto"}),
        ("analysis_warnings", {"affected_lines": -1}),
        ("ai_diagnoses", {"status": "NOT_REQUESTED"}),
        ("ai_diagnoses", {"used_context": -1}),
        ("ai_diagnoses", {"used_context": 2}),
        ("ai_diagnoses", {"diagnosis_schema_version": 0}),
        ("ai_diagnoses", {"status": "COMPLETED"}),
        ("ai_diagnoses", {"status": "COMPLETED", "result_json": "{}"}),
        ("ai_diagnoses", {"status": "FAILED", "result_json": "{}"}),
    ],
)
def test_invalid_rows_are_rejected(
    seeded_engine: Engine, table: str, overrides: dict[str, object]
) -> None:
    values = _candidate_values(table)
    values.update(overrides)
    with pytest.raises(IntegrityError), seeded_engine.begin() as connection:
        connection.execute(Base.metadata.tables[table].insert(), values)


@pytest.mark.parametrize(
    ("table", "overrides"),
    [
        (
            "analyses",
            {
                "application_name": "x" * 120,
                "original_filename": "x" * 255,
                "file_size_bytes": 2097152,
                "processing_status": "COMPLETED_WITH_WARNINGS",
            },
        ),
        ("analyses", {"file_size_bytes": 1}),
        ("analysis_contexts", {"original_size_bytes": 1}),
        ("analysis_contexts", {"original_size_bytes": 20480}),
        (
            "issue_groups",
            {
                "severity": "WARN",
                "normalized_message": "x" * 1000,
                "exception_type": "x" * 200,
                "logger": "x" * 255,
                "http_path": "x" * 500,
                "http_status": 100,
            },
        ),
        ("issue_groups", {"severity": "CRITICAL", "http_status": 599}),
        ("issue_samples", {"sample_order": 3, "sanitized_excerpt": "x" * 1200}),
        ("analysis_warnings", {"affected_lines": 0}),
        (
            "ai_diagnoses",
            {
                "status": "COMPLETED",
                "result_json": "{}",
                "generated_at": CREATED_AT,
                "used_context": 1,
            },
        ),
        ("ai_diagnoses", {"status": "FAILED"}),
    ],
)
def test_boundary_rows_are_accepted(
    seeded_engine: Engine, table: str, overrides: dict[str, object]
) -> None:
    values = _candidate_values(table)
    values.update(overrides)
    with seeded_engine.begin() as connection:
        connection.execute(Base.metadata.tables[table].insert(), values)


@pytest.mark.parametrize("table", sorted(TABLES - {"analyses"}))
def test_orphan_rows_are_rejected(migrated_engine: Engine, table: str) -> None:
    with pytest.raises(IntegrityError), migrated_engine.begin() as connection:
        connection.execute(Base.metadata.tables[table].insert(), _row_values(table))


@pytest.mark.parametrize("table", sorted(TABLES))
def test_unique_keys_are_enforced(migrated_engine: Engine, table: str) -> None:
    with migrated_engine.begin() as connection:
        _insert_graph(connection)
    values = _row_values(table)
    if table == "issue_groups":
        values["id"] = str(uuid4())
    elif table == "analysis_warnings":
        with migrated_engine.connect() as connection:
            warning_id = connection.scalar(select(Base.metadata.tables[table].c.id))
            assert warning_id is not None
            values["id"] = warning_id
    with pytest.raises(IntegrityError), migrated_engine.begin() as connection:
        connection.execute(Base.metadata.tables[table].insert(), values)


def test_three_samples_are_allowed_but_a_fourth_is_rejected(seeded_engine: Engine) -> None:
    with seeded_engine.begin() as connection:
        for order in (1, 2, 3):
            values = _row_values("issue_samples")
            values["sample_order"] = order
            connection.execute(Base.metadata.tables["issue_samples"].insert(), values)
    values = _row_values("issue_samples")
    values["sample_order"] = 4
    with pytest.raises(IntegrityError), seeded_engine.begin() as connection:
        connection.execute(Base.metadata.tables["issue_samples"].insert(), values)
    with seeded_engine.connect() as connection:
        assert (
            connection.scalar(
                select(func.count()).select_from(Base.metadata.tables["issue_samples"])
            )
            == 3
        )


def test_delete_analysis_cascades_without_affecting_another(migrated_engine: Engine) -> None:
    other_analysis, other_group = str(uuid4()), str(uuid4())
    with migrated_engine.begin() as connection:
        _insert_graph(connection)
        _insert_graph(connection, analysis_id=other_analysis, group_id=other_group)
        connection.execute(delete(Analysis).where(Analysis.id == ANALYSIS_ID))
    with migrated_engine.connect() as connection:
        for table in INSERT_ORDER:
            assert (
                connection.scalar(select(func.count()).select_from(Base.metadata.tables[table]))
                == 1
            )
        assert connection.scalar(select(Analysis.id)) == other_analysis
        assert connection.exec_driver_sql("PRAGMA foreign_key_check").all() == []


def test_delete_group_cascades_only_its_samples(migrated_engine: Engine) -> None:
    with migrated_engine.begin() as connection:
        _insert_graph(connection)
        connection.execute(delete(IssueGroup).where(IssueGroup.id == GROUP_ID))
    with migrated_engine.connect() as connection:
        for table in INSERT_ORDER:
            expected = 0 if table in ("issue_groups", "issue_samples") else 1
            assert (
                connection.scalar(select(func.count()).select_from(Base.metadata.tables[table]))
                == expected
            )


def test_partial_graph_is_rolled_back_on_failure(migrated_engine: Engine) -> None:
    with pytest.raises(IntegrityError), migrated_engine.begin() as connection:
        _insert_graph(connection)
        values = _row_values("issue_samples")
        values["sample_order"] = 4
        connection.execute(Base.metadata.tables["issue_samples"].insert(), values)
    with migrated_engine.connect() as connection:
        for table in INSERT_ORDER:
            assert (
                connection.scalar(select(func.count()).select_from(Base.metadata.tables[table]))
                == 0
            )
        assert (
            connection.exec_driver_sql("SELECT version_num FROM alembic_version").scalar_one()
            == "0003_generic_format"
        )


def test_orm_round_trip_preserves_text_and_nullable_fields(migrated_engine: Engine) -> None:
    with Session(migrated_engine) as session, session.begin():
        session.add(Analysis(**_row_values("analyses")))
        session.flush()
        group = _row_values("issue_groups")
        group["first_seen"] = "2026-11-09T12:00:00"
        session.add(IssueGroup(**group))
    with Session(migrated_engine) as session:
        analysis = session.get(Analysis, ANALYSIS_ID)
        stored_group = session.get(IssueGroup, GROUP_ID)
        assert analysis is not None and stored_group is not None
        assert analysis.created_at == CREATED_AT
        assert analysis.application_name is None
        assert stored_group.first_seen == "2026-11-09T12:00:00"
        assert stored_group.last_seen is None


def test_alembic_cli_uses_settings_without_touching_user_data(tmp_path: Path) -> None:
    folder = tmp_path / "datos con % y \u00f1"
    folder.mkdir()
    path = folder / "cli.db"
    url = URL.create("sqlite+pysqlite", database=str(path))
    environment = {**os.environ, "DATABASE_URL": str(url)}
    arguments = [sys.executable, "-m", "alembic", "-c", str(ROOT / "alembic.ini")]
    subprocess.run(
        [*arguments, "upgrade", "head"],
        cwd=tmp_path,
        env=environment,
        capture_output=True,
        text=True,
        check=True,
    )
    subprocess.run(
        [*arguments, "check"],
        cwd=tmp_path,
        env=environment,
        capture_output=True,
        text=True,
        check=True,
    )
    engine = create_sqlite_engine(url)
    try:
        assert set(inspect(engine).get_table_names()) == TABLES | ACCOUNT_TABLES | {
            "alembic_version"
        }
    finally:
        engine.dispose()


def test_offline_migration_generates_sql_without_creating_a_database(tmp_path: Path) -> None:
    path = tmp_path / "offline.db"
    output = subprocess.run(
        [
            sys.executable,
            "-m",
            "alembic",
            "-c",
            str(ROOT / "alembic.ini"),
            "upgrade",
            "head",
            "--sql",
        ],
        cwd=tmp_path,
        env={**os.environ, "DATABASE_URL": str(URL.create("sqlite", database=str(path)))},
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    for table in TABLES:
        assert f"CREATE TABLE {table} (" in output
    assert not path.exists()
    with closing(sqlite3.connect(":memory:")) as database:
        database.execute("PRAGMA foreign_keys=ON")
        database.executescript(output)
        assert database.execute("PRAGMA foreign_key_check").fetchall() == []
        definition = database.execute(
            "SELECT sql FROM sqlite_master WHERE name = 'analyses'"
        ).fetchone()[0]
        assert definition.count("'GENERIC'") == 2
        assert database.execute("SELECT version_num FROM alembic_version").fetchone() == (
            "0003_generic_format",
        )


def test_foreign_keys_are_enabled_on_each_connection(sqlite_engine: Engine) -> None:
    with sqlite_engine.connect() as first, sqlite_engine.connect() as second:
        assert first.connection.dbapi_connection is not second.connection.dbapi_connection
        assert first.exec_driver_sql("PRAGMA foreign_keys").scalar_one() == 1
        assert second.exec_driver_sql("PRAGMA foreign_keys").scalar_one() == 1
    sqlite_engine.dispose()
    with sqlite_engine.connect() as renewed:
        assert renewed.exec_driver_sql("PRAGMA foreign_keys").scalar_one() == 1


def test_ddl_rolls_back_without_an_implicit_commit(sqlite_engine: Engine) -> None:
    with sqlite_engine.connect() as connection:
        connection.exec_driver_sql("CREATE TABLE transaction_probe (id INTEGER PRIMARY KEY)")
        connection.rollback()
    assert inspect(sqlite_engine).get_table_names() == []


@pytest.mark.parametrize("url", ["postgresql://localhost/demo", "sqlite+aiosqlite://"])
def test_unsupported_database_drivers_are_rejected(url: str) -> None:
    with pytest.raises(ValueError, match="solo admite SQLite"):
        create_sqlite_engine(url)
