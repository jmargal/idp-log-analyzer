"""Bibliotecas privadas reutilizables; los analisis conservan sus propios snapshots."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Request, Response

from app.api.accounts import CurrentUser, store
from app.core.errors import AppError, ErrorCode
from app.schemas.accounts import (
    ApplicationDTO,
    ApplicationInput,
    ApplicationPageDTO,
    ContextDTO,
    ContextInput,
    ContextPageDTO,
)
from app.schemas.errors import ErrorResponse
from app.security.sanitization import sanitize_text
from app.security.upload_validation import validate_context_file

router = APIRouter(
    tags=["bibliotecas privadas"],
    responses={
        status: {"model": ErrorResponse}
        for status in (400, 401, 403, 404, 409, 413, 415, 422, 500, 503)
    },
)
PageNumber = Annotated[int, Query(ge=1)]
PageSize = Annotated[int, Query(ge=1, le=100)]
Search = Annotated[str, Query(max_length=120)]


def _name(value: str) -> str:
    name = sanitize_text(value).text.strip()
    if not 1 <= len(name) <= 120:
        raise AppError(ErrorCode.INVALID_FIELD)
    return name


def _application_values(payload: ApplicationInput) -> dict[str, object]:
    name = _name(payload.name)
    description = sanitize_text(payload.description).text
    if len(description) > 2000:
        raise AppError(ErrorCode.INVALID_FIELD)
    return {"name": name, "name_key": name.casefold(), "description": description}


def _context_values(request: Request, payload: ContextInput) -> dict[str, object]:
    try:
        encoded = payload.markdown.encode("utf-8")
    except UnicodeError:
        raise AppError(ErrorCode.INVALID_TEXT_ENCODING) from None
    validated = validate_context_file(
        "contexto.md", encoded, max_bytes=request.app.state.settings.context_max_bytes
    )
    markdown = sanitize_text(validated.text).text
    if len(markdown.encode("utf-8")) > request.app.state.settings.context_max_bytes:
        raise AppError(ErrorCode.CONTEXT_FILE_TOO_LARGE)
    return {"name": _name(payload.name), "sanitized_markdown": markdown}


@router.get("/applications", response_model=ApplicationPageDTO)
def applications(
    request: Request,
    user: CurrentUser,
    page: PageNumber = 1,
    page_size: PageSize = 20,
    search: Search = "",
) -> dict[str, object]:
    return store(request).list_resources("applications", user.id, page, page_size, search.strip())


@router.post("/applications", response_model=ApplicationDTO, status_code=201)
def create_application(
    payload: ApplicationInput, request: Request, response: Response, user: CurrentUser
) -> dict[str, object]:
    saved = store(request).save_resource("applications", user.id, _application_values(payload))
    response.headers["Location"] = f"/api/v1/applications/{saved['id']}"
    return saved


@router.put("/applications/{resource_id}", response_model=ApplicationDTO)
def update_application(
    resource_id: UUID, payload: ApplicationInput, request: Request, user: CurrentUser
) -> dict[str, object]:
    return store(request).save_resource(
        "applications", user.id, _application_values(payload), resource_id
    )


@router.delete("/applications/{resource_id}", status_code=204)
def delete_application(resource_id: UUID, request: Request, user: CurrentUser) -> None:
    store(request).delete_resource("applications", user.id, resource_id)


@router.get("/contexts", response_model=ContextPageDTO)
def contexts(
    request: Request,
    user: CurrentUser,
    page: PageNumber = 1,
    page_size: PageSize = 20,
    search: Search = "",
) -> dict[str, object]:
    return store(request).list_resources("contexts", user.id, page, page_size, search.strip())


@router.post("/contexts", response_model=ContextDTO, status_code=201)
def create_context(
    payload: ContextInput, request: Request, response: Response, user: CurrentUser
) -> dict[str, object]:
    saved = store(request).save_resource("contexts", user.id, _context_values(request, payload))
    response.headers["Location"] = f"/api/v1/contexts/{saved['id']}"
    return saved


@router.get("/contexts/{resource_id}", response_model=ContextDTO)
def context_detail(resource_id: UUID, request: Request, user: CurrentUser) -> dict[str, object]:
    return store(request).resource("contexts", user.id, resource_id)


@router.put("/contexts/{resource_id}", response_model=ContextDTO)
def update_context(
    resource_id: UUID, payload: ContextInput, request: Request, user: CurrentUser
) -> dict[str, object]:
    return store(request).save_resource(
        "contexts", user.id, _context_values(request, payload), resource_id
    )


@router.delete("/contexts/{resource_id}", status_code=204)
def delete_context(resource_id: UUID, request: Request, user: CurrentUser) -> None:
    store(request).delete_resource("contexts", user.id, resource_id)
