"""Cuentas, sesiones revocables y bibliotecas con propietario obligatorio."""

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from typing import Literal
from uuid import UUID, uuid4

from sqlalchemy import delete, func, insert, select, update
from sqlalchemy.engine import Connection, Engine
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.core.errors import AppError, ErrorCode
from app.db.models import Analysis, Base, User, UserSession
from app.domain.accounts import AccountSession, UserIdentity
from app.domain.persistence import PersistenceError

ResourceKind = Literal["applications", "contexts"]


def _stamp(value: datetime) -> str:
    return value.isoformat(timespec="microseconds").replace("+00:00", "Z")


class AccountStore:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    @contextmanager
    def _transaction(
        self, conflict: ErrorCode = ErrorCode.RESOURCE_CONFLICT
    ) -> Iterator[Connection]:
        try:
            with self._engine.begin() as connection:
                yield connection
        except IntegrityError:
            raise AppError(conflict) from None
        except SQLAlchemyError:
            raise PersistenceError("No se pudo completar la operacion de cuentas.") from None

    def register(
        self, username: str, password_hash: str, token_hash: str, hours: int
    ) -> AccountSession:
        now = datetime.now(UTC)
        identity = UserIdentity(uuid4(), username, now)
        expires = now + timedelta(hours=hours)
        with self._transaction(ErrorCode.ACCOUNT_UNAVAILABLE) as connection:
            connection.execute(
                insert(User),
                {
                    "id": str(identity.id),
                    "username": username,
                    "password_hash": password_hash,
                    "created_at": _stamp(now),
                    "is_active": 1,
                },
            )
            connection.execute(
                insert(UserSession),
                {
                    "token_hash": token_hash,
                    "user_id": str(identity.id),
                    "created_at": _stamp(now),
                    "expires_at": _stamp(expires),
                },
            )
        return AccountSession(identity, expires)

    def credentials(self, username: str) -> tuple[UserIdentity, str] | None:
        with self._transaction() as connection:
            row = (
                connection.execute(
                    select(User).where(
                        User.username == username,
                        User.is_active == 1,
                    )
                )
                .mappings()
                .one_or_none()
            )
            if row is None:
                return None
            return UserIdentity(
                UUID(row["id"]), row["username"], datetime.fromisoformat(row["created_at"])
            ), row["password_hash"]

    def open_session(
        self, user: UserIdentity, expected_hash: str, token_hash: str, hours: int
    ) -> AccountSession:
        now = datetime.now(UTC)
        expires = now + timedelta(hours=hours)
        with self._transaction() as connection:
            if (
                connection.scalar(
                    select(User.id).where(
                        User.id == str(user.id),
                        User.password_hash == expected_hash,
                        User.is_active == 1,
                    )
                )
                is None
            ):
                raise AppError(ErrorCode.INVALID_CREDENTIALS)
            connection.execute(delete(UserSession).where(UserSession.expires_at <= _stamp(now)))
            old = (
                select(UserSession.token_hash)
                .where(UserSession.user_id == str(user.id))
                .order_by(
                    UserSession.created_at.desc(),
                    UserSession.token_hash,
                )
                .offset(9)
            )
            connection.execute(delete(UserSession).where(UserSession.token_hash.in_(old)))
            connection.execute(
                insert(UserSession),
                {
                    "token_hash": token_hash,
                    "user_id": str(user.id),
                    "created_at": _stamp(now),
                    "expires_at": _stamp(expires),
                },
            )
        return AccountSession(user, expires)

    def session(self, token_hash: str) -> AccountSession | None:
        with self._transaction() as connection:
            row = (
                connection.execute(
                    select(
                        User.id,
                        User.username,
                        User.created_at,
                        UserSession.expires_at,
                    )
                    .join(UserSession, UserSession.user_id == User.id)
                    .where(
                        UserSession.token_hash == token_hash,
                        UserSession.expires_at > _stamp(datetime.now(UTC)),
                        User.is_active == 1,
                    )
                )
                .mappings()
                .one_or_none()
            )
            if row is None:
                return None
            return AccountSession(
                UserIdentity(
                    UUID(row["id"]), row["username"], datetime.fromisoformat(row["created_at"])
                ),
                datetime.fromisoformat(row["expires_at"]),
            )

    def revoke(self, token_hash: str) -> None:
        with self._transaction() as connection:
            connection.execute(delete(UserSession).where(UserSession.token_hash == token_hash))

    def change_password(self, user_id: UUID, expected_hash: str, password_hash: str) -> None:
        with self._transaction() as connection:
            changed = connection.execute(
                update(User)
                .where(
                    User.id == str(user_id),
                    User.password_hash == expected_hash,
                    User.is_active == 1,
                )
                .values(password_hash=password_hash)
                .returning(User.id)
            ).scalar_one_or_none()
            if changed is None:
                raise AppError(ErrorCode.INVALID_CREDENTIALS)
            connection.execute(delete(UserSession).where(UserSession.user_id == str(user_id)))

    def list_resources(
        self, kind: ResourceKind, user_id: UUID, page: int, size: int, search: str
    ) -> dict[str, object]:
        table = Base.metadata.tables[
            "user_applications" if kind == "applications" else "user_contexts"
        ]
        columns = [
            column
            for column in table.columns
            if column.name not in {"user_id", "name_key", "sanitized_markdown"}
        ]
        filters = [table.c.user_id == str(user_id)]
        if search:
            filters.append(table.c.name.icontains(search, autoescape=True))
        with self._transaction() as connection:
            total = connection.scalar(select(func.count()).select_from(table).where(*filters)) or 0
            start = (page - 1) * size
            items = (
                []
                if start >= total
                else [
                    dict(row)
                    for row in connection.execute(
                        select(*columns)
                        .where(*filters)
                        .order_by(table.c.name, table.c.id)
                        .limit(size)
                        .offset(start),
                    ).mappings()
                ]
            )
        pages = (total + size - 1) // size
        return {
            "items": items,
            "pagination": {
                "page": page,
                "page_size": size,
                "total": total,
                "total_pages": pages,
                "has_next": page < pages,
            },
        }

    def resource(self, kind: ResourceKind, user_id: UUID, resource_id: UUID) -> dict[str, object]:
        table = Base.metadata.tables[
            "user_applications" if kind == "applications" else "user_contexts"
        ]
        columns = [column for column in table.columns if column.name not in {"user_id", "name_key"}]
        with self._transaction() as connection:
            row = (
                connection.execute(
                    select(*columns).where(
                        table.c.id == str(resource_id),
                        table.c.user_id == str(user_id),
                    )
                )
                .mappings()
                .one_or_none()
            )
            if row is None:
                raise AppError(ErrorCode.RESOURCE_NOT_FOUND)
            return dict(row)

    def save_resource(
        self,
        kind: ResourceKind,
        user_id: UUID,
        values: dict[str, object],
        resource_id: UUID | None = None,
    ) -> dict[str, object]:
        table = Base.metadata.tables[
            "user_applications" if kind == "applications" else "user_contexts"
        ]
        now = _stamp(datetime.now(UTC))
        changed_id = resource_id or uuid4()
        with self._transaction() as connection:
            if resource_id is None:
                connection.execute(
                    table.insert(),
                    {
                        **values,
                        "id": str(changed_id),
                        "user_id": str(user_id),
                        "created_at": now,
                        "updated_at": now,
                    },
                )
            else:
                changes = {**values, "updated_at": now}
                if kind == "contexts":
                    changes["version"] = table.c.version + 1
                changed = connection.execute(
                    table.update()
                    .where(
                        table.c.id == str(resource_id),
                        table.c.user_id == str(user_id),
                    )
                    .values(**changes)
                    .returning(table.c.id)
                ).scalar_one_or_none()
                if changed is None:
                    raise AppError(ErrorCode.RESOURCE_NOT_FOUND)
        return self.resource(kind, user_id, changed_id)

    def delete_resource(self, kind: ResourceKind, user_id: UUID, resource_id: UUID) -> None:
        table = Base.metadata.tables[
            "user_applications" if kind == "applications" else "user_contexts"
        ]
        with self._transaction() as connection:
            removed = connection.execute(
                table.delete()
                .where(
                    table.c.id == str(resource_id),
                    table.c.user_id == str(user_id),
                )
                .returning(table.c.id)
            ).scalar_one_or_none()
            if removed is None:
                raise AppError(ErrorCode.RESOURCE_NOT_FOUND)

    def adopt_legacy(self, username: str) -> int:
        with self._transaction() as connection:
            owner = connection.scalar(
                select(User.id).where(User.username == username, User.is_active == 1)
            )
            if owner is None:
                raise AppError(ErrorCode.RESOURCE_NOT_FOUND)
            changed = connection.execute(
                update(Analysis)
                .where(Analysis.owner_id.is_(None))
                .values(owner_id=owner)
                .returning(Analysis.id)
            )
            return len(changed.all())
