"""ADR-037: ampliar formatos conservando el grafo y las claves foraneas activas."""

from io import StringIO
from pathlib import Path
from runpy import run_path
from types import FunctionType

import sqlalchemy as sa
from alembic import op
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy.engine import Connection

revision: str = "0003_generic_format"
down_revision: str | None = "0002_accounts"
branch_labels: str | None = None
depends_on: str | None = None

_TABLES = (
    "analyses",
    "analysis_statistics",
    "analysis_contexts",
    "issue_groups",
    "issue_samples",
    "analysis_warnings",
    "ai_diagnoses",
)


def _create_analyses(table: sa.Table, connection: Connection) -> None:
    """Conservar owner_id como REFERENCES de columna para el downgrade de 0002."""
    restored = sa.Table(
        table.name,
        sa.MetaData(),
        *(
            sa.Column(
                column.name,
                column.type,
                primary_key=column.primary_key,
                nullable=column.nullable,
                server_default=column.server_default,
            )
            for column in table.columns
            if column.name != "owner_id"
        ),
        *(
            sa.CheckConstraint(str(constraint.sqltext))
            for constraint in table.constraints
            if isinstance(constraint, sa.CheckConstraint)
        ),
    )
    restored.create(connection)
    connection.exec_driver_sql("ALTER TABLE analyses ADD COLUMN owner_id TEXT REFERENCES users(id)")


def _rebuild(*, generic: bool) -> None:
    connection = op.get_bind()
    metadata = sa.MetaData()
    metadata.reflect(bind=connection, only=list(_TABLES))
    tables = [metadata.tables[name] for name in _TABLES]
    placeholders = ",".join("?" for name in _TABLES)
    schema_objects = (
        connection.exec_driver_sql(
            "SELECT sql FROM sqlite_master WHERE type IN ('index','trigger') "
            f"AND tbl_name IN ({placeholders}) AND sql IS NOT NULL ORDER BY type, name",
            _TABLES,
        )
        .scalars()
        .all()
    )
    analyses = metadata.tables["analyses"]
    formats = "'SPRING_BOOT','PYTHON_LOGGING','NGINX_ACCESS','JSON_LINES'"
    if generic:
        formats += ",'GENERIC'"
    for column in ("requested_format", "detected_format"):
        for constraint in list(analyses.constraints):
            if isinstance(constraint, sa.CheckConstraint) and str(constraint.sqltext).startswith(
                f"{column} IN "
            ):
                analyses.constraints.remove(constraint)
        choices = f"'AUTO',{formats}" if column == "requested_format" else formats
        analyses.append_constraint(sa.CheckConstraint(f"{column} IN ({choices})"))
    for table in tables:
        connection.exec_driver_sql(
            f'CREATE TEMP TABLE "_fmt01_{table.name}" AS SELECT * FROM "{table.name}"'
        )
        table.indexes.clear()
    for table in reversed(tables):
        table.drop(connection)
    for table in tables:
        if table.name == "analyses":
            _create_analyses(table, connection)
        else:
            table.create(connection)
        columns = ",".join(f'"{column.name}"' for column in table.columns)
        connection.exec_driver_sql(
            f'INSERT INTO "{table.name}" ({columns}) SELECT {columns} FROM "_fmt01_{table.name}"'
        )
        connection.exec_driver_sql(f'DROP TABLE "_fmt01_{table.name}"')
    for statement in schema_objects:
        connection.exec_driver_sql(statement)
    if connection.exec_driver_sql("PRAGMA foreign_key_check").first() is not None:
        raise RuntimeError("La migracion de formatos no conserva la integridad referencial.")


def _offline_upgrade() -> None:
    """Emitir el esquema canonico congelado sin conectar a ninguna base."""
    output = StringIO()
    context = MigrationContext.configure(
        dialect_name="sqlite", opts={"as_sql": True, "output_buffer": output}
    )
    initial = run_path(str(Path(__file__).with_name("0001_initial.py")))["upgrade"]
    if not isinstance(initial, FunctionType):
        raise RuntimeError("No se pudo cargar la definicion del esquema inicial.")
    initial.__globals__["op"] = Operations(context)
    initial()
    for name in _TABLES:
        op.execute(f'CREATE TEMP TABLE "_fmt01_{name}" AS SELECT * FROM "{name}"')
    for name in reversed(_TABLES):
        op.execute(f'DROP TABLE "{name}"')
    op.execute(output.getvalue().replace("'JSON_LINES')", "'JSON_LINES','GENERIC')"))
    op.execute("ALTER TABLE analyses ADD COLUMN owner_id TEXT REFERENCES users(id)")
    op.create_index(
        "ix_analyses_owner_created", "analyses", ["owner_id", sa.text("created_at DESC"), "id"]
    )
    for name in _TABLES:
        op.execute(f'INSERT INTO "{name}" SELECT * FROM "_fmt01_{name}"')
        op.execute(f'DROP TABLE "_fmt01_{name}"')


def upgrade() -> None:
    if op.get_context().as_sql:
        _offline_upgrade()
    else:
        _rebuild(generic=True)


def downgrade() -> None:
    connection = op.get_bind()
    if connection.scalar(
        sa.text(
            "SELECT count(*) FROM analyses "
            "WHERE requested_format = 'GENERIC' OR detected_format = 'GENERIC'"
        )
    ):
        raise RuntimeError("No se puede retirar GENERIC mientras existan analisis de ese formato.")
    _rebuild(generic=False)
