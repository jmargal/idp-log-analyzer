"""Adaptador HTTP de preview, fuera del contrato de negocio v1 (ADR-014)."""

import json

from fastapi import APIRouter, Request, Response
from starlette.concurrency import run_in_threadpool

from app.api.uploads import UPLOAD_REQUEST_BODY, read_uploads
from app.core.config import Settings
from app.schemas.preview import PreviewResponse
from app.services.preview import preview_log

router = APIRouter(tags=["Vista previa local"])


@router.post(
    "/preview/logs",
    response_model=PreviewResponse,
    summary="Previsualizar un log sin guardar el resultado",
    openapi_extra=UPLOAD_REQUEST_BODY,
)
async def preview(request: Request) -> Response:
    settings: Settings = request.app.state.settings
    inputs = await read_uploads(request)
    result = await run_in_threadpool(
        preview_log,
        *inputs.log_file,
        inputs.requested_format,
        settings.log_max_bytes,
        context_file=inputs.context_file,
        application=inputs.application,
        context_max_bytes=settings.context_max_bytes,
    )
    return Response(
        json.dumps(result.model_dump(mode="json", by_alias=True), ensure_ascii=True),
        media_type="application/json",
        headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
    )
