from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


@pytest.fixture
def settings(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Settings:
    # Aísla los tests de variables del sistema y de un `.env` local.
    for name in (
        "AI_PROVIDER",
        "AI_API_KEY",
        "AI_MODEL",
        "AI_FALLBACK_PROVIDER",
        "AI_FALLBACK_API_KEY",
        "AI_FALLBACK_MODEL",
        "AI_TIMEOUT_SECONDS",
        "AI_MAX_GROUPS",
        "AI_MAX_OUTPUT_TOKENS",
        "LOG_MAX_BYTES",
        "CONTEXT_MAX_BYTES",
        "AUTH_ENABLED",
        "AUTH_COOKIE_SECURE",
        "AUTH_SESSION_HOURS",
        "ALLOWED_HOSTS",
    ):
        monkeypatch.delenv(name, raising=False)
    return Settings(
        _env_file=None,
        database_url=f"sqlite:///{tmp_path / 'unused.db'}",
        allowed_hosts=("127.0.0.1", "localhost", "::1", "testserver"),
    )


@pytest.fixture
def app(settings: Settings) -> FastAPI:
    return create_app(settings)


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client
