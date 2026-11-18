"""Entradas y salidas de cuentas y bibliotecas privadas, ADR-027."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator

from app.schemas.analyses import PaginationDTO
from app.security.accounts import normalize_username, validate_password


class AccountDTO(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class CredentialsInput(AccountDTO):
    username: str = Field(min_length=3, max_length=64)
    password: SecretStr = Field(min_length=1, max_length=128)

    @field_validator("username")
    @classmethod
    def normalized_username(cls, value: str) -> str:
        return normalize_username(value)


class RegistrationInput(CredentialsInput):
    @field_validator("password")
    @classmethod
    def valid_password(cls, value: SecretStr) -> SecretStr:
        validate_password(value.get_secret_value())
        return value


class PasswordInput(AccountDTO):
    current_password: SecretStr = Field(min_length=1, max_length=128)
    new_password: SecretStr = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def valid_new_password(cls, value: SecretStr) -> SecretStr:
        validate_password(value.get_secret_value())
        return value


class UserDTO(AccountDTO):
    model_config = ConfigDict(extra="forbid", frozen=True, from_attributes=True)
    id: UUID
    username: str
    created_at: datetime


class SessionDTO(AccountDTO):
    enabled: bool
    user: UserDTO | None = None
    csrf_token: str | None = None
    expires_at: datetime | None = None


class ApplicationInput(AccountDTO):
    name: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=2000)


class ContextInput(AccountDTO):
    name: str = Field(min_length=1, max_length=120)
    markdown: str = Field(min_length=1, max_length=20480)


class ApplicationDTO(AccountDTO):
    id: UUID
    name: str
    description: str
    created_at: datetime
    updated_at: datetime


class ContextSummaryDTO(AccountDTO):
    id: UUID
    name: str
    version: int
    created_at: datetime
    updated_at: datetime


class ContextDTO(ContextSummaryDTO):
    sanitized_markdown: str


class ApplicationPageDTO(AccountDTO):
    items: tuple[ApplicationDTO, ...]
    pagination: PaginationDTO


class ContextPageDTO(AccountDTO):
    items: tuple[ContextSummaryDTO, ...]
    pagination: PaginationDTO
