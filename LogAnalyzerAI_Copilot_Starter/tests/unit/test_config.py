"""Configuración: defaults seguros y límites contractuales no ampliables."""

import logging

import pytest
from pydantic import SecretStr, ValidationError
from uvicorn.logging import AccessFormatter

from app.ai.contracts import AINotConfiguredError, AIProvider
from app.ai.gemini import GeminiProvider
from app.ai.providers import create_ai_provider
from app.core.config import CONTRACT_CONTEXT_MAX_BYTES, CONTRACT_LOG_MAX_BYTES, Settings
from app.core.logging import configure_logging


def test_defaults_are_safe(settings: Settings) -> None:
    assert settings.app_host == "127.0.0.1"
    assert Settings(_env_file=None).frontend_origins == (
        "http://127.0.0.1:5173",
        "http://localhost:5173",
    )
    assert settings.log_max_bytes == CONTRACT_LOG_MAX_BYTES == 2_097_152
    assert settings.context_max_bytes == CONTRACT_CONTEXT_MAX_BYTES == 20_480
    assert settings.ai_provider == "disabled"
    assert settings.ai_api_key is None
    assert settings.ai_fallback_provider == "disabled"
    assert settings.ai_fallback_api_key is None


@pytest.mark.parametrize(
    "host", ["*", "*.example", "", "http://localhost", "localhost:8000", "-bad", "a..b"]
)
def test_allowed_hosts_are_explicit_names_or_addresses(host: str) -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, allowed_hosts=(host,))


def test_allowed_hosts_defaults_and_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    assert Settings(_env_file=None).allowed_hosts == ("127.0.0.1", "localhost", "::1")
    monkeypatch.setenv("ALLOWED_HOSTS", '["LOCALHOST", "::1", "audit.example"]')
    assert Settings(_env_file=None).allowed_hosts == ("localhost", "::1", "audit.example")
    with pytest.raises(ValidationError):
        Settings(_env_file=None, allowed_hosts=())


def test_env_overrides_are_read(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LOG_MAX_BYTES", "1024")

    assert Settings(_env_file=None).log_max_bytes == 1024


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("LOG_MAX_BYTES", str(CONTRACT_LOG_MAX_BYTES + 1)),
        ("CONTEXT_MAX_BYTES", str(CONTRACT_CONTEXT_MAX_BYTES + 1)),
        ("LOG_MAX_BYTES", "0"),
        ("AI_PROVIDER", "unsupported"),
        ("AI_PROVIDER", "openai"),
        ("AI_FALLBACK_PROVIDER", "gemini"),
        ("AI_FALLBACK_PROVIDER", "unsupported"),
        ("AI_TIMEOUT_SECONDS", "nan"),
        ("AI_TIMEOUT_SECONDS", "inf"),
        ("AI_TIMEOUT_SECONDS", "0"),
        ("AI_MAX_OUTPUT_TOKENS", "0"),
        ("AI_MAX_OUTPUT_TOKENS", "8193"),
        ("APP_LOG_LEVEL", "VERBOSE"),
    ],
)
def test_invalid_values_fail_at_startup(
    monkeypatch: pytest.MonkeyPatch, name: str, value: str
) -> None:
    monkeypatch.setenv(name, value)

    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_api_key_is_not_exposed_in_repr(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AI_API_KEY", "sk-test-no-real")

    settings = Settings(_env_file=None)

    assert "sk-test-no-real" not in repr(settings)
    assert settings.ai_api_key is not None
    assert settings.ai_api_key.get_secret_value() == "sk-test-no-real"


def test_gemini_configuration_is_opt_in(
    monkeypatch: pytest.MonkeyPatch, settings: Settings
) -> None:
    monkeypatch.setenv("AI_PROVIDER", "gemini")
    monkeypatch.setenv("AI_MODEL", "gemini-synthetic-model")
    configured = Settings(_env_file=None, database_url=settings.database_url)
    assert configured.ai_provider == "gemini"
    assert configured.ai_model == "gemini-synthetic-model"
    assert configured.ai_api_key is None and settings.ai_provider == "disabled"


def test_openai_fallback_configuration_is_opt_in_and_secrets_are_hidden(
    monkeypatch: pytest.MonkeyPatch, settings: Settings
) -> None:
    monkeypatch.setenv("AI_PROVIDER", "gemini")
    monkeypatch.setenv("AI_API_KEY", "synthetic-gemini-key")
    monkeypatch.setenv("AI_MODEL", "synthetic-gemini-model")
    monkeypatch.setenv("AI_FALLBACK_PROVIDER", "openai")
    monkeypatch.setenv("AI_FALLBACK_API_KEY", "synthetic-openai-key")
    monkeypatch.setenv("AI_FALLBACK_MODEL", "synthetic-openai-model")
    configured = Settings(_env_file=None, database_url=settings.database_url)
    provider = create_ai_provider(configured)
    assert configured.ai_fallback_provider == "openai"
    assert configured.ai_fallback_api_key is not None
    assert configured.ai_fallback_model == "synthetic-openai-model"
    assert isinstance(provider, AIProvider) and provider.name == "gemini"
    assert "synthetic-gemini-key" not in repr(configured)
    assert "synthetic-openai-key" not in repr(configured)


def test_incomplete_openai_fallback_does_not_block_primary_gemini(
    monkeypatch: pytest.MonkeyPatch, settings: Settings
) -> None:
    monkeypatch.setenv("AI_PROVIDER", "gemini")
    monkeypatch.setenv("AI_API_KEY", "synthetic-gemini-key")
    monkeypatch.setenv("AI_MODEL", "synthetic-gemini-model")
    monkeypatch.setenv("AI_FALLBACK_PROVIDER", "openai")
    configured = Settings(_env_file=None, database_url=settings.database_url)
    provider = create_ai_provider(configured)
    assert provider.name == "gemini"
    assert provider.model == "synthetic-gemini-model"


def test_frontend_origins_are_read_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FRONTEND_ORIGINS", '["http://localhost:5174/", "https://console.example"]')

    assert Settings(_env_file=None).frontend_origins == (
        "http://localhost:5174",
        "https://console.example",
    )


@pytest.mark.parametrize(
    "origin",
    [
        "*",
        "null",
        "file:///frontend",
        "https://*.example",
        "http://localhost:5173/path",
        "http://user:secret@localhost:5173",
        "http://localhost:5173?key=test",
        "http://localhost:5173#fragment",
    ],
)
def test_frontend_origin_must_be_an_explicit_http_origin(origin: str) -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, frontend_origins=(origin,))


@pytest.mark.parametrize("provider", ["fake", "gemini"])
def test_ai_provider_configuration_is_explicit_and_does_not_call_network(
    monkeypatch: pytest.MonkeyPatch, settings: Settings, provider: str
) -> None:
    monkeypatch.setenv("AI_PROVIDER", provider)
    monkeypatch.setenv("AI_API_KEY", "synthetic-config-key")
    monkeypatch.setenv("AI_MODEL", "synthetic-model")
    monkeypatch.setenv("AI_MAX_OUTPUT_TOKENS", "1024")
    configured = Settings(_env_file=None, database_url=settings.database_url)
    instance = create_ai_provider(configured)
    assert isinstance(instance, AIProvider) and instance.name == provider
    if isinstance(instance, GeminiProvider):
        assert instance.model == "synthetic-model" and instance.max_output_tokens == 1024
    assert "synthetic-config-key" not in repr(instance)


@pytest.mark.parametrize(
    "changes",
    [
        {},
        {"ai_provider": "gemini"},
        {"ai_provider": "gemini", "ai_model": "synthetic-model"},
        {"ai_provider": "gemini", "ai_api_key": SecretStr("synthetic-config-key")},
        {"ai_provider": "gemini", "ai_api_key": SecretStr(""), "ai_model": "synthetic-model"},
    ],
)
def test_unconfigured_ai_is_a_safe_on_demand_error(
    settings: Settings, changes: dict[str, object]
) -> None:
    configured = settings.model_copy(update=changes)
    with pytest.raises(AINotConfiguredError):
        create_ai_provider(configured)
    assert settings.ai_provider == "disabled" and settings.ai_max_output_tokens == 2048


@pytest.mark.parametrize(
    "target",
    [
        "/api/v1/analyses?application=secreto-sintetico",
        "/api/v1/analyses?%6bey=secreto-sintetico#privado",
        "/api/v1/analyses",
    ],
)
def test_access_logging_omits_query_and_preserves_protocol(target: str) -> None:
    configure_logging("INFO")
    record = logging.LogRecord(
        "uvicorn.access",
        logging.INFO,
        "",
        0,
        '%s - "%s %s HTTP/%s" %d',
        ("127.0.0.1:1234", "GET", target, "1.1", 200),
        None,
    )
    assert logging.getLogger("uvicorn.access").filter(record)
    rendered = AccessFormatter(fmt="%(request_line)s %(status_code)s", use_colors=False).format(
        record
    )
    assert "GET /api/v1/analyses HTTP/1.1" in rendered and "200" in rendered
    assert "?" not in rendered and "secreto-sintetico" not in rendered and "privado" not in rendered


def test_access_logging_configuration_is_idempotent_and_http_details_are_muted() -> None:
    configure_logging("INFO")
    before = len(logging.getLogger("uvicorn.access").filters)
    configure_logging("DEBUG")
    assert len(logging.getLogger("uvicorn.access").filters) == before
    assert logging.getLogger("httpx").level == logging.WARNING
    assert logging.getLogger("httpcore").level == logging.WARNING
