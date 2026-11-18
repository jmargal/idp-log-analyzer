"""Migracion aditiva y aislamiento C6 entre dos propietarios sinteticos."""

from uuid import UUID, uuid4

import pytest
from alembic import command
from sqlalchemy import func, insert, inspect, select
from sqlalchemy.engine import Engine

from app.core.errors import AppError
from app.db.accounts import AccountStore
from app.db.models import Base, User
from app.db.repository import SQLitePersistenceGateway
from app.domain.persistence import AnalysisQuery, GroupQuery
from tests.integration.test_persistence import (
    ANALYSIS_ID,
    TABLES,
    _insert_graph,
    _migration_config,
)
from tests.integration.test_persistence import (
    sqlite_engine as sqlite_engine,
)
from tests.integration.test_repository import _rich_snapshot


def test_upgrade_preserves_existing_graph_and_ownership(sqlite_engine: Engine) -> None:
    with sqlite_engine.begin() as connection:
        command.upgrade(_migration_config(connection), "0001_initial")
        _insert_graph(connection)
        before = {
            table: connection.execute(select(Base.metadata.tables[table])).mappings().all()
            for table in TABLES - {"analyses"}
        }
        command.upgrade(_migration_config(connection), "head")
        assert connection.exec_driver_sql("PRAGMA foreign_key_check").all() == []
        assert (
            connection.scalar(select(func.count()).select_from(Base.metadata.tables["analyses"]))
            == 1
        )
        for table, rows in before.items():
            assert connection.execute(select(Base.metadata.tables[table])).mappings().all() == rows
        assert connection.exec_driver_sql("SELECT owner_id FROM analyses").scalar_one() is None
    assert SQLitePersistenceGateway(sqlite_engine).get(uuid4()) is None
    assert set(inspect(sqlite_engine).get_table_names()) == TABLES | {
        "users",
        "user_sessions",
        "user_applications",
        "user_contexts",
        "alembic_version",
    }


def test_owner_is_enforced_for_every_repository_operation(sqlite_engine: Engine) -> None:
    with sqlite_engine.begin() as connection:
        command.upgrade(_migration_config(connection), "head")
        first_id, second_id = uuid4(), uuid4()
        connection.execute(
            insert(User),
            [
                {
                    "id": str(first_id),
                    "username": "primero",
                    "password_hash": "hash-sintetico",
                    "created_at": "2026-11-09T12:00:00Z",
                },
                {
                    "id": str(second_id),
                    "username": "segundo",
                    "password_hash": "hash-sintetico",
                    "created_at": "2026-11-09T12:00:00Z",
                },
            ],
        )
        _insert_graph(connection)
    first = SQLitePersistenceGateway(sqlite_engine, owner_id=first_id)
    second = SQLitePersistenceGateway(sqlite_engine, owner_id=second_id)
    snapshot = _rich_snapshot()
    first.save(snapshot)
    assert first.get(snapshot.metadata.id) == snapshot
    assert first.list_analyses(AnalysisQuery()).total == 1
    assert second.list_analyses(AnalysisQuery()).total == 0
    assert second.get(snapshot.metadata.id) is None
    assert second.list_groups(snapshot.metadata.id, GroupQuery()) is None
    assert second.get_diagnosis(snapshot.metadata.id) is None
    assert not second.delete(snapshot.metadata.id)
    assert first.get(UUID(ANALYSIS_ID)) is None
    assert first.get_diagnosis(UUID(ANALYSIS_ID)) is None
    assert not first.delete(UUID(ANALYSIS_ID))
    assert first.delete(snapshot.metadata.id)


def test_legacy_gateway_does_not_require_accounts_columns(sqlite_engine: Engine) -> None:
    with sqlite_engine.begin() as connection:
        command.upgrade(_migration_config(connection), "0001_initial")
    gateway = SQLitePersistenceGateway(sqlite_engine)
    snapshot = _rich_snapshot()
    gateway.save(snapshot)
    assert gateway.get(snapshot.metadata.id) == snapshot
    assert gateway.list_analyses(AnalysisQuery()).total == 1


def test_adoption_is_explicit_and_never_steals_owned_analyses(sqlite_engine: Engine) -> None:
    with sqlite_engine.begin() as connection:
        command.upgrade(_migration_config(connection), "head")
        _insert_graph(connection)
    accounts = AccountStore(sqlite_engine)
    accounts.register("primero", "hash-sintetico", "a" * 64, 8)
    credentials = accounts.credentials("primero")
    assert credentials is not None
    assert (
        SQLitePersistenceGateway(sqlite_engine, owner_id=credentials[0].id)
        .list_analyses(AnalysisQuery())
        .total
        == 0
    )
    with pytest.raises(AppError):
        accounts.adopt_legacy("no-existe")
    assert accounts.adopt_legacy("primero") == 1
    accounts.register("segundo", "hash-sintetico", "b" * 64, 8)
    assert accounts.adopt_legacy("segundo") == 0
    assert accounts.adopt_legacy("primero") == 0
    with pytest.raises(RuntimeError), sqlite_engine.begin() as connection:
        command.downgrade(_migration_config(connection), "0001_initial")
