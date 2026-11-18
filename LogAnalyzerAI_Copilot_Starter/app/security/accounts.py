"""Credenciales Argon2id y tokens opacos; sin red, almacenamiento o sesiones globales."""

import hashlib
import re
import secrets

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

_PASSWORDS = PasswordHasher(time_cost=2, memory_cost=19456, parallelism=1)


def normalize_username(value: str) -> str:
    normalized = value.strip().casefold()
    if re.fullmatch(r"[a-z0-9][a-z0-9_.-]{2,63}", normalized) is None:
        raise ValueError(
            "El usuario debe tener entre 3 y 64 letras ASCII, numeros, puntos o guiones."
        )
    return normalized


def validate_password(value: str) -> str:
    if not 8 <= len(value) <= 128 or not value.strip():
        raise ValueError("La contraseña debe tener entre 8 y 128 caracteres y no estar vacía.")
    try:
        value.encode("utf-8")
    except UnicodeError:
        raise ValueError("La contraseña debe contener texto UTF-8 válido.") from None
    return value


def hash_password(value: str) -> str:
    return _PASSWORDS.hash(validate_password(value))


def verify_password(value: str, encoded: str) -> bool:
    if len(value) > 128:
        return False
    try:
        return _PASSWORDS.verify(encoded, value)
    except (InvalidHashError, VerificationError, UnicodeError):
        return False


def new_session_token() -> str:
    return secrets.token_urlsafe(32)


def token_digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def csrf_token(session_token: str) -> str:
    return token_digest("csrf\0" + session_token)
