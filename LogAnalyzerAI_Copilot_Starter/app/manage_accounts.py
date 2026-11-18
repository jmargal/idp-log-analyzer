"""Asignacion explicita del historial anterior; no crea usuarios ni migra esquemas."""

import argparse

from app.core.config import get_settings
from app.core.errors import AppError
from app.db.accounts import AccountStore
from app.db.engine import create_sqlite_engine
from app.security.accounts import normalize_username


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Asignar los analisis sin propietario a un usuario existente."
    )
    parser.add_argument("--username", required=True)
    parser.add_argument("--confirm", action="store_true", required=True)
    arguments = parser.parse_args()
    username = normalize_username(arguments.username)
    engine = create_sqlite_engine(get_settings().database_url)
    try:
        count = AccountStore(engine).adopt_legacy(username)
    except AppError:
        parser.exit(1, "No se pudo asignar el historial. Comprueba el usuario y el esquema.\n")
    finally:
        engine.dispose()
    print(f"Analisis asignados: {count}.")


if __name__ == "__main__":
    main()
