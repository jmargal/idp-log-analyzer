"""Motores SQLite con integridad referencial y transacciones DDL explicitas."""

import sqlite3

from sqlalchemy import create_engine, event
from sqlalchemy.engine import URL, Connection, Engine, make_url
from sqlalchemy.pool import ConnectionPoolEntry


def _configure_connection(connection: sqlite3.Connection, record: ConnectionPoolEntry) -> None:
    connection.isolation_level = None
    cursor = connection.cursor()
    try:
        cursor.execute("PRAGMA foreign_keys=ON")
    finally:
        cursor.close()


def _begin_transaction(connection: Connection) -> None:
    connection.exec_driver_sql("BEGIN")


def create_sqlite_engine(database_url: str | URL) -> Engine:
    """Crear un motor sin abrir conexiones, crear directorios ni instalar el esquema."""
    url = make_url(database_url)
    if url.drivername not in ("sqlite", "sqlite+pysqlite"):
        raise ValueError("La persistencia solo admite SQLite mediante pysqlite.")
    engine = create_engine(url, connect_args={"check_same_thread": False}, hide_parameters=True)
    event.listen(engine, "connect", _configure_connection)
    event.listen(engine, "begin", _begin_transaction)
    return engine
