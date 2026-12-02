"""Manejadores globales: toda respuesta de error usa la envoltura `ErrorResponse`.

El `request_id` se genera siempre en servidor (no se acepta del cliente) y se devuelve
también en la cabecera `X-Request-ID`.
"""

import logging
from collections.abc import Awaitable, Callable, Mapping
from ipaddress import ip_address
from typing import Any
from urllib.parse import urlsplit
from uuid import uuid4

from fastapi import FastAPI, Request, Response
from fastapi.exception_handlers import http_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.errors import ERROR_CATALOG, AppError, ErrorCode
from app.domain.persistence import DiagnosisInProgressError, PersistenceError
from app.schemas.errors import ErrorBody, ErrorResponse

REQUEST_ID_HEADER = "X-Request-ID"

logger = logging.getLogger(__name__)


def get_request_id(request: Request) -> str:
    request_id: str | None = getattr(request.state, "request_id", None)
    if request_id is None:
        request_id = str(uuid4())
        request.state.request_id = request_id
    return request_id


# Errores de enrutado de Starlette que se exponen con la envoltura homogénea (ADR-008).
_ROUTING_ERRORS: dict[int, ErrorCode] = {
    404: ErrorCode.ROUTE_NOT_FOUND,
    405: ErrorCode.METHOD_NOT_ALLOWED,
}


def _error_response(
    request: Request,
    status_code: int,
    code: ErrorCode,
    message: str,
    details: dict[str, Any],
    extra_headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    request_id = get_request_id(request)
    body = ErrorResponse(
        error=ErrorBody(code=code, message=message, details=details, request_id=request_id)
    )
    return JSONResponse(
        status_code=status_code,
        content=body.model_dump(mode="json"),
        headers={
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Type": (
                "application/json; charset=utf-8"
                if request.scope["path"].startswith("/api/v1/")
                else "application/json"
            ),
            **(extra_headers or {}),
            REQUEST_ID_HEADER: request_id,
        },
    )


async def _handle_app_error(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, AppError)
    return _error_response(request, exc.status_code, exc.code, exc.message, exc.details)


async def _handle_validation_error(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)
    # Solo ubicaciones de los campos: nunca se devuelve el valor recibido.
    fields = sorted({".".join(str(part) for part in err.get("loc", ())) for err in exc.errors()})
    code = ErrorCode.INVALID_FIELD
    if request.url.path.startswith("/api/v1/analyses"):
        if {"path.analysis_id", "query.baseline_id"}.intersection(fields):
            code = ErrorCode.INVALID_ANALYSIS_ID
        elif {"query.page", "query.page_size"}.intersection(fields):
            code = ErrorCode.INVALID_PAGINATION
        elif {"query.created_from", "query.created_to"}.intersection(fields):
            code = ErrorCode.INVALID_DATE_RANGE
    status_code, message = ERROR_CATALOG[code]
    return _error_response(request, status_code, code, message, {"fields": fields})


async def _handle_persistence_error(request: Request, exc: Exception) -> JSONResponse:
    code = (
        ErrorCode.DIAGNOSIS_IN_PROGRESS
        if isinstance(exc, DiagnosisInProgressError)
        else ErrorCode.PERSISTENCE_ERROR
    )
    status_code, message = ERROR_CATALOG[code]
    return _error_response(request, status_code, code, message, {})


async def _handle_http_exception(request: Request, exc: Exception) -> Response:
    assert isinstance(exc, StarletteHTTPException)
    code = _ROUTING_ERRORS.get(exc.status_code)
    if code is None:
        return await http_exception_handler(request, exc)
    status_code, message = ERROR_CATALOG[code]
    # Conserva cabeceras de protocolo como `Allow` en 405.
    return _error_response(request, status_code, code, message, {}, exc.headers)


async def _handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    request_id = get_request_id(request)
    # Solo el tipo: el mensaje podría contener fragmentos de entradas no confiables.
    logger.error("Error no controlado %s request_id=%s", type(exc).__name__, request_id)
    status_code, message = ERROR_CATALOG[ErrorCode.INTERNAL_ERROR]
    return _error_response(request, status_code, ErrorCode.INTERNAL_ERROR, message, {})


def _valid_host(request: Request) -> bool:
    hosts = request.headers.getlist("host")
    if (
        len(hosts) != 1
        or not hosts[0]
        or any(ord(character) <= 32 or ord(character) == 127 for character in hosts[0])
    ):
        return False
    try:
        authority = urlsplit("//" + hosts[0])
        hostname = authority.hostname
        if (
            hostname is None
            or authority.username is not None
            or authority.password is not None
            or authority.path
            or authority.query
            or authority.fragment
            or authority.netloc != hosts[0]
            or authority.port == 0
        ):
            return False
        try:
            hostname = ip_address(hostname).compressed
        except ValueError:
            hostname = hostname.lower()
        return hostname in request.app.state.settings.allowed_hosts
    except ValueError:
        return False


async def _request_id_middleware(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    request_id = get_request_id(request)
    if not _valid_host(request):
        status_code, message = ERROR_CATALOG[ErrorCode.INVALID_FIELD]
        return _error_response(request, status_code, ErrorCode.INVALID_FIELD, message, {})
    response = await call_next(request)
    response.headers.setdefault(REQUEST_ID_HEADER, request_id)
    if request.url.path.startswith("/api/v1/"):
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        if response.headers.get("Content-Type") == "application/json":
            response.headers["Content-Type"] = "application/json; charset=utf-8"
    return response


def register_error_handling(app: FastAPI) -> None:
    app.middleware("http")(_request_id_middleware)
    app.add_exception_handler(AppError, _handle_app_error)
    app.add_exception_handler(PersistenceError, _handle_persistence_error)
    app.add_exception_handler(RequestValidationError, _handle_validation_error)
    app.add_exception_handler(StarletteHTTPException, _handle_http_exception)
    app.add_exception_handler(Exception, _handle_unexpected_error)
