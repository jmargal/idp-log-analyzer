"""Identidad y sesion de usuario; sin credenciales HTTP ni dependencias de almacenamiento."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(frozen=True, slots=True)
class UserIdentity:
    id: UUID
    username: str
    created_at: datetime


@dataclass(frozen=True, slots=True)
class AccountSession:
    user: UserIdentity
    expires_at: datetime
