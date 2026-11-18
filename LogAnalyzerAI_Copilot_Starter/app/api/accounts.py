"""Registro local, sesiones privadas y bibliotecas; sin tokens en respuestas o logs."""

import secrets
from collections import deque
from threading import Lock
from time import monotonic
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response

from app.core.errors import AppError, ErrorCode
from app.db.accounts import AccountStore
from app.domain.accounts import AccountSession, UserIdentity
from app.schemas.accounts import (
    CredentialsInput,
    PasswordInput,
    RegistrationInput,
    SessionDTO,
    UserDTO,
)
from app.schemas.errors import ErrorResponse
from app.security.accounts import (
    csrf_token,
    hash_password,
    new_session_token,
    token_digest,
    verify_password,
)

COOKIE_NAME = "loganalyzer_session"
router = APIRouter(
    prefix="/auth",
    tags=["cuentas"],
    responses={
        status: {"model": ErrorResponse} for status in (401, 403, 409, 413, 422, 429, 500, 503)
    },
)


class AuthLimiter:
    def __init__(self) -> None:
        self._attempts: dict[str, deque[float]] = {}
        self._lock = Lock()

    def check(self, key: str) -> None:
        now = monotonic()
        with self._lock:
            if key not in self._attempts and len(self._attempts) >= 4096:
                self._attempts.pop(next(iter(self._attempts)))
            attempts = self._attempts.setdefault(key, deque())
            while attempts and attempts[0] <= now - 60:
                attempts.popleft()
            if len(attempts) >= 10:
                raise AppError(ErrorCode.RATE_LIMITED)
            attempts.append(now)


def store(request: Request) -> AccountStore:
    accounts: AccountStore = request.app.state.accounts
    return accounts


def enabled(request: Request) -> None:
    if not request.app.state.settings.auth_enabled:
        raise AppError(ErrorCode.AUTH_DISABLED)


def check_origin(
    request: Request, *, allow_absent: bool = False, error_code: ErrorCode = ErrorCode.CSRF_REJECTED
) -> None:
    origins = request.headers.getlist("origin")
    if not origins and allow_absent:
        return
    allowed = {*request.app.state.settings.frontend_origins, str(request.base_url).rstrip("/")}
    if len(origins) != 1 or origins[0] not in allowed:
        raise AppError(error_code)


def read_session(request: Request) -> AccountSession | None:
    token = request.cookies.get(COOKIE_NAME, "")
    if (
        len(token) != 43
        or not token.isascii()
        or not all(character.isalnum() or character in "_-" for character in token)
    ):
        return None
    return store(request).session(token_digest(token))


def require_access(request: Request) -> UserIdentity | None:
    if not request.app.state.settings.auth_enabled:
        if request.method not in {"GET", "HEAD", "OPTIONS"}:
            check_origin(request, allow_absent=True, error_code=ErrorCode.INVALID_FIELD)
        return None
    session = read_session(request)
    if session is None:
        raise AppError(ErrorCode.AUTH_REQUIRED)
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        check_origin(request)
        supplied = request.headers.get("x-csrf-token", "")
        if (
            len(supplied) != 64
            or not supplied.isascii()
            or not secrets.compare_digest(supplied, csrf_token(request.cookies[COOKIE_NAME]))
        ):
            raise AppError(ErrorCode.CSRF_REJECTED)
    return session.user


def require_user(
    request: Request, identity: Annotated[UserIdentity | None, Depends(require_access)]
) -> UserIdentity:
    enabled(request)
    if identity is None:
        raise AppError(ErrorCode.AUTH_REQUIRED)
    return identity


CurrentUser = Annotated[UserIdentity, Depends(require_user)]


def _limit(request: Request) -> None:
    enabled(request)
    check_origin(request)
    limiter: AuthLimiter = request.app.state.auth_limiter
    limiter.check(request.client.host if request.client else "local")


def _response(
    request: Request, response: Response, session: AccountSession, token: str
) -> SessionDTO:
    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=request.app.state.settings.auth_session_hours * 3600,
        httponly=True,
        secure=request.app.state.settings.auth_cookie_secure,
        samesite="strict",
        path="/",
    )
    response.headers["Cache-Control"] = "no-store"
    return SessionDTO(
        enabled=True,
        user=UserDTO.model_validate(session.user),
        csrf_token=csrf_token(token),
        expires_at=session.expires_at,
    )


@router.get("/session", response_model=SessionDTO)
def session_status(request: Request, response: Response) -> SessionDTO:
    response.headers["Cache-Control"] = "no-store"
    if not request.app.state.settings.auth_enabled:
        if request.headers.get("origin") in request.app.state.settings.frontend_origins:
            response.headers["Access-Control-Allow-Credentials"] = "true"
        return SessionDTO(enabled=False)
    session = read_session(request)
    if session is None:
        response.delete_cookie(COOKIE_NAME, path="/")
        return SessionDTO(enabled=True)
    return SessionDTO(
        enabled=True,
        user=UserDTO.model_validate(session.user),
        csrf_token=csrf_token(request.cookies[COOKIE_NAME]),
        expires_at=session.expires_at,
    )


@router.post("/register", response_model=SessionDTO, status_code=201)
def register(payload: RegistrationInput, request: Request, response: Response) -> SessionDTO:
    _limit(request)
    token = new_session_token()
    session = store(request).register(
        payload.username,
        hash_password(payload.password.get_secret_value()),
        token_digest(token),
        request.app.state.settings.auth_session_hours,
    )
    return _response(request, response, session, token)


@router.post("/login", response_model=SessionDTO)
def login(payload: CredentialsInput, request: Request, response: Response) -> SessionDTO:
    _limit(request)
    credentials = store(request).credentials(payload.username)
    encoded = credentials[1] if credentials else request.app.state.dummy_password_hash
    valid = verify_password(payload.password.get_secret_value(), encoded)
    if credentials is None or not valid:
        raise AppError(ErrorCode.INVALID_CREDENTIALS)
    token = new_session_token()
    session = store(request).open_session(
        credentials[0],
        credentials[1],
        token_digest(token),
        request.app.state.settings.auth_session_hours,
    )
    return _response(request, response, session, token)


@router.post("/logout", status_code=204)
def logout(request: Request, response: Response, user: CurrentUser) -> None:
    store(request).revoke(token_digest(request.cookies[COOKIE_NAME]))
    response.delete_cookie(COOKIE_NAME, path="/")
    response.headers["Cache-Control"] = "no-store"


@router.post("/password", status_code=204)
def change_password(
    payload: PasswordInput, request: Request, response: Response, user: CurrentUser
) -> None:
    _limit(request)
    credentials = store(request).credentials(user.username)
    if credentials is None or not verify_password(
        payload.current_password.get_secret_value(), credentials[1]
    ):
        raise AppError(ErrorCode.INVALID_CREDENTIALS)
    store(request).change_password(
        user.id, credentials[1], hash_password(payload.new_password.get_secret_value())
    )
    response.delete_cookie(COOKIE_NAME, path="/")
