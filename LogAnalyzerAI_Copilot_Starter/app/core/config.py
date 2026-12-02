"""Configuración única de la aplicación, leída de variables de entorno y `.env` opcional.

Ver docs/07-operacion/CONFIGURATION_SPEC.md. Los límites de tamaño solo pueden reducirse
respecto al contrato MVP, nunca ampliarse sin cambiar la especificación.
"""

import re
from functools import lru_cache
from ipaddress import ip_address
from typing import Literal

from pydantic import AnyHttpUrl, Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Techos contractuales del anexo técnico §0 (2 MiB y 20 KiB).
CONTRACT_LOG_MAX_BYTES = 2_097_152
CONTRACT_CONTEXT_MAX_BYTES = 20_480


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "local"
    app_host: str = "127.0.0.1"
    app_port: int = Field(default=8000, ge=1, le=65535)
    allowed_hosts: tuple[str, ...] = ("127.0.0.1", "localhost", "::1")
    frontend_origins: tuple[str, ...] = (
        "http://127.0.0.1:5173",
        "http://localhost:5173",
    )
    database_url: str = "sqlite:///./data/loganalyzer.db"
    auth_enabled: bool = False
    auth_cookie_secure: bool = False
    auth_session_hours: int = Field(default=8, ge=1, le=24)
    log_max_bytes: int = Field(default=CONTRACT_LOG_MAX_BYTES, ge=1, le=CONTRACT_LOG_MAX_BYTES)
    context_max_bytes: int = Field(
        default=CONTRACT_CONTEXT_MAX_BYTES, ge=1, le=CONTRACT_CONTEXT_MAX_BYTES
    )
    ai_provider: Literal["disabled", "fake", "gemini"] = "disabled"
    ai_api_key: SecretStr | None = None
    ai_model: str | None = None
    ai_fallback_provider: Literal["disabled", "openai"] = "disabled"
    ai_fallback_api_key: SecretStr | None = None
    ai_fallback_model: str | None = None
    ai_timeout_seconds: float = Field(default=250, gt=0, allow_inf_nan=False)
    ai_max_groups: int = Field(default=10, ge=1)
    ai_max_output_tokens: int = Field(default=2048, ge=1, le=8192)
    app_log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    @field_validator("allowed_hosts")
    @classmethod
    def validate_allowed_hosts(cls, hosts: tuple[str, ...]) -> tuple[str, ...]:
        if not hosts:
            raise ValueError("Debe autorizarse al menos un host explicito.")
        normalized = []
        for host in hosts:
            try:
                normalized.append(ip_address(host).compressed)
            except ValueError:
                if len(host) > 253 or not all(
                    re.fullmatch(r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?", label)
                    for label in host.split(".")
                ):
                    raise ValueError(
                        "Los hosts deben ser IP o nombres explicitos sin puerto."
                    ) from None
                normalized.append(host.lower())
        return tuple(dict.fromkeys(normalized))

    @field_validator("frontend_origins")
    @classmethod
    def validate_frontend_origins(cls, origins: tuple[str, ...]) -> tuple[str, ...]:
        normalized = []
        for origin in origins:
            url = AnyHttpUrl(origin)
            if (
                url.host is None
                or "*" in url.host
                or url.username is not None
                or url.password is not None
                or url.path not in (None, "/")
                or url.query is not None
                or url.fragment is not None
            ):
                raise ValueError(
                    "El origen del frontal debe ser HTTP(S), sin rutas ni credenciales."
                )
            normalized.append(str(url).rstrip("/"))
        return tuple(normalized)


@lru_cache
def get_settings() -> Settings:
    return Settings()
