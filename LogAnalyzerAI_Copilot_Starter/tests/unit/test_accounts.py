"""Reglas de credenciales y secretos de sesion de la ampliacion de cuentas."""

import asyncio
import json

import pytest
from starlette.types import Message, Receive, Scope, Send

from app.api.account_limits import AccountBodyLimitMiddleware
from app.security.accounts import (
    csrf_token,
    hash_password,
    new_session_token,
    normalize_username,
    token_digest,
    validate_password,
    verify_password,
)


@pytest.mark.parametrize("value", ["", "ab", "admin@demo", "a/b", "a" * 65, "usuario con espacio"])
def test_invalid_username(value: str) -> None:
    with pytest.raises(ValueError):
        normalize_username(value)


def test_username_normalization() -> None:
    assert normalize_username("  Usuario.Demo-1  ") == "usuario.demo-1"


@pytest.mark.parametrize("value", ["", "a" * 7, "a" * 129, " " * 16, "\ud800" + "a" * 8])
def test_invalid_password(value: str) -> None:
    with pytest.raises(ValueError):
        validate_password(value)


def test_password_limits_and_spaces_are_preserved() -> None:
    assert validate_password("a" * 8) == "a" * 8
    assert validate_password("a" * 128) == "a" * 128
    assert validate_password(" clave sintetica ") == " clave sintetica "


def test_argon2id_with_random_salt_and_safe_verification() -> None:
    password = "clave sintetica de pruebas"
    encoded = hash_password(password)
    assert encoded.startswith("$argon2id$")
    assert encoded != hash_password(password)
    assert password not in encoded
    assert verify_password(password, encoded)
    assert not verify_password("clave incorrecta", encoded)
    assert not verify_password(password, "hash-no-valido")
    assert not verify_password("a" * 129, encoded)
    assert not verify_password("\ud800" + "a" * 8, encoded)


def test_session_and_csrf_tokens_are_distinct() -> None:
    first, second = new_session_token(), new_session_token()
    assert len(first) == 43
    assert first != second
    assert len(token_digest(first)) == 64
    assert first not in token_digest(first)
    assert csrf_token(first) != token_digest(first)
    assert csrf_token(first) != csrf_token(second)


def test_json_body_limit_counts_actual_fragments() -> None:
    sent: list[Message] = []
    received = iter(
        [
            {"type": "http.request", "body": b"x" * 2048, "more_body": True},
            {"type": "http.request", "body": b"x" * 2049, "more_body": False},
        ]
    )

    async def forbidden(scope: Scope, receive: Receive, send: Send) -> None:
        pytest.fail("El JSON demasiado grande no debe llegar al parser o al hash.")

    async def receive() -> Message:
        return next(received)

    async def send(message: Message) -> None:
        sent.append(message)

    scope: Scope = {
        "type": "http",
        "method": "POST",
        "path": "/api/v1/auth/register",
        "headers": [(b"content-length", b"1")],
    }
    asyncio.run(AccountBodyLimitMiddleware(forbidden)(scope, receive, send))
    assert sent[0]["status"] == 413
    assert json.loads(sent[1]["body"])["error"]["code"] == "REQUEST_TOO_LARGE"
