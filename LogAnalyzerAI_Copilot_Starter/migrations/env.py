"""Migraciones SQLite con DATABASE_URL de Settings y conexiones sin estado global."""

from alembic import context
from sqlalchemy.engine import Connection

from app.core.config import get_settings
from app.db.engine import create_sqlite_engine
from app.db.models import Base


def _run_connected(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=Base.metadata,
        compare_type=True,
        compare_server_default=True,
        transactional_ddl=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations() -> None:
    supplied = context.config.attributes.get("connection")
    if supplied is not None:
        if not isinstance(supplied, Connection):
            raise TypeError("La migracion requiere una conexion SQLAlchemy.")
        _run_connected(supplied)
        return
    url = context.config.get_main_option("sqlalchemy.url") or get_settings().database_url
    engine = create_sqlite_engine(url)
    try:
        if context.is_offline_mode():
            context.configure(
                url=engine.url,
                target_metadata=Base.metadata,
                literal_binds=True,
                transactional_ddl=True,
            )
            with context.begin_transaction():
                context.run_migrations()
        else:
            with engine.connect() as connection:
                _run_connected(connection)
    finally:
        engine.dispose()


run_migrations()
