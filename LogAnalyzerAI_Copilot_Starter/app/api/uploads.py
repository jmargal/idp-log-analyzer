"""Lectura multipart acotada compartida por preview y creacion persistente."""

from collections.abc import AsyncGenerator
from dataclasses import dataclass

from fastapi import Request
from python_multipart.exceptions import MultipartParseError
from starlette.datastructures import UploadFile
from starlette.formparsers import MultiPartException, MultiPartParser

from app.core.config import Settings
from app.core.errors import AppError, ErrorCode
from app.domain.events import LogFormat
from app.security.upload_validation import read_limited

MULTIPART_OVERHEAD_BYTES = 65_536
UPLOAD_REQUEST_BODY = {
    "requestBody": {
        "required": True,
        "content": {
            "multipart/form-data": {
                "schema": {
                    "type": "object",
                    "description": (
                        "Subida multipart. El nombre real del archivo debe conservar una "
                        "extensión admitida."
                    ),
                    "required": ["log_file"],
                    "properties": {
                        "log_file": {
                            "type": "string",
                            "format": "binary",
                            "description": (
                                "Archivo UTF-8. Hasta 2 MiB, con extensión .log, .txt o .jsonl."
                            ),
                        },
                        "context_file": {
                            "type": "string",
                            "format": "binary",
                            "description": (
                                "Contexto Markdown UTF-8 opcional de hasta 20 KiB; extensión .md."
                            ),
                        },
                        "application": {
                            "type": "string",
                            "minLength": 1,
                            "maxLength": 120,
                            "description": "Nombre opcional de la aplicación asociada al snapshot.",
                            "example": "Pedidos",
                        },
                        "format": {
                            "type": "string",
                            "description": (
                                "Formato solicitado. AUTO detecta el perfil inequívocamente; "
                                "GENERIC conserva una línea no vacía por registro."
                            ),
                            "enum": [item.value for item in LogFormat],
                            "default": "AUTO",
                            "example": "AUTO",
                        },
                    },
                    "additionalProperties": False,
                }
            }
        },
    },
}


@dataclass(frozen=True)
class UploadInputs:
    log_file: tuple[str, bytes]
    context_file: tuple[str, bytes] | None
    application: str | None
    requested_format: LogFormat


async def read_uploads(request: Request) -> UploadInputs:
    settings: Settings = request.app.state.settings
    origin = request.headers.get("origin")
    if (
        origin is not None
        and origin != str(request.base_url).rstrip("/")
        and origin not in settings.frontend_origins
    ):
        raise AppError(ErrorCode.INVALID_FIELD)
    content_type = request.headers.get("content-type", "").split(";", 1)[0].lower()
    if not content_type:
        raise AppError(ErrorCode.MISSING_LOG_FILE)
    if content_type != "multipart/form-data":
        raise AppError(ErrorCode.INVALID_FIELD)
    request_limit = settings.log_max_bytes + settings.context_max_bytes + MULTIPART_OVERHEAD_BYTES

    async def limited_stream() -> AsyncGenerator[bytes, None]:
        received = 0
        async for chunk in request.stream():
            received += len(chunk)
            if received > request_limit:
                raise MultiPartException("UPLOAD_BODY_TOO_LARGE")
            yield chunk

    multipart = MultiPartParser(
        request.headers, limited_stream(), max_files=2, max_fields=2, max_part_size=1024
    )
    form = None
    try:
        form = await multipart.parse()
        if any(
            key not in {"log_file", "context_file", "format", "application"}
            or len(form.getlist(key)) != 1
            for key in form
        ):
            raise AppError(ErrorCode.INVALID_FIELD)
        upload = form.get("log_file")
        if not isinstance(upload, UploadFile):
            raise AppError(ErrorCode.MISSING_LOG_FILE)
        context_upload = form.get("context_file")
        if context_upload is not None and not isinstance(context_upload, UploadFile):
            raise AppError(ErrorCode.INVALID_FIELD)
        application = form.get("application")
        if application is not None and not isinstance(application, str):
            raise AppError(ErrorCode.INVALID_FIELD)
        raw_format = form.get("format", "AUTO")
        if not isinstance(raw_format, str):
            raise AppError(ErrorCode.INVALID_FIELD)
        try:
            requested = LogFormat(raw_format)
        except ValueError:
            raise AppError(ErrorCode.INVALID_FIELD) from None
        content = await read_limited(upload, max_bytes=settings.log_max_bytes)
        context_file = None
        if isinstance(context_upload, UploadFile):
            context_file = (
                context_upload.filename or "",
                await read_limited(
                    context_upload, max_bytes=settings.context_max_bytes, is_context=True
                ),
            )
        return UploadInputs((upload.filename or "", content), context_file, application, requested)
    except MultiPartException as error:
        code = (
            ErrorCode.LOG_FILE_TOO_LARGE
            if error.message == "UPLOAD_BODY_TOO_LARGE"
            else ErrorCode.INVALID_FIELD
        )
        raise AppError(code) from None
    except MultipartParseError:
        raise AppError(ErrorCode.INVALID_FIELD) from None
    finally:
        if form is not None:
            await form.close()
        for temporary in multipart._files_to_close_on_error:
            temporary.close()
