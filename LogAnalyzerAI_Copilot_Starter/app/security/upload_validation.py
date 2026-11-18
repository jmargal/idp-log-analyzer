"""T14: validacion acotada de texto y metadatos, sin interpretar Markdown ni sanear secretos."""

import hashlib
import re
from dataclasses import dataclass
from pathlib import PureWindowsPath
from typing import Protocol

from app.core.config import CONTRACT_CONTEXT_MAX_BYTES, CONTRACT_LOG_MAX_BYTES
from app.core.errors import AppError, ErrorCode
from app.domain.events import LogFormat

READ_CHUNK_BYTES = 65_536
_BINARY_CONTROLS = re.compile(rb"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


class AsyncByteReader(Protocol):
    async def read(self, size: int = -1) -> bytes: ...


@dataclass(frozen=True, slots=True, kw_only=True)
class ValidatedTextFile:
    """Texto transitorio validado; no garantiza ausencia de secretos."""

    filename: str
    text: str
    size_bytes: int
    original_sha256: str


@dataclass(frozen=True, slots=True, kw_only=True)
class ValidatedInputs:
    log_file: ValidatedTextFile
    context_file: ValidatedTextFile | None
    application: str | None
    requested_format: LogFormat


def _check_limit(max_bytes: int, is_context: bool) -> None:
    ceiling = CONTRACT_CONTEXT_MAX_BYTES if is_context else CONTRACT_LOG_MAX_BYTES
    if isinstance(max_bytes, bool) or not 1 <= max_bytes <= ceiling:
        raise ValueError("El limite debe ser positivo y no superar el techo contractual")


def _size_error(is_context: bool) -> ErrorCode:
    return ErrorCode.CONTEXT_FILE_TOO_LARGE if is_context else ErrorCode.LOG_FILE_TOO_LARGE


def _is_utf8(text: str) -> bool:
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def _safe_filename(filename: str) -> str:
    name = PureWindowsPath(filename).name
    if (
        not name.strip()
        or len(name) > 255
        or name in {".", ".."}
        or any(character in name for character in '/\\:<>|?*"')
        or any(ord(character) < 32 or ord(character) == 127 for character in name)
        or not _is_utf8(name)
    ):
        raise AppError(ErrorCode.INVALID_FIELD)
    return name


def _validate_file(
    filename: str, content: bytes, *, max_bytes: int, is_context: bool
) -> ValidatedTextFile:
    _check_limit(max_bytes, is_context)
    name = _safe_filename(filename)
    allowed = {".md"} if is_context else {".log", ".txt", ".jsonl"}
    if PureWindowsPath(name).suffix.lower() not in allowed:
        raise AppError(
            ErrorCode.UNSUPPORTED_CONTEXT_EXTENSION
            if is_context
            else ErrorCode.UNSUPPORTED_LOG_EXTENSION
        )
    if len(content) > max_bytes:
        raise AppError(_size_error(is_context))
    if _BINARY_CONTROLS.search(content) is not None:
        raise AppError(ErrorCode.INVALID_TEXT_ENCODING)
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise AppError(ErrorCode.INVALID_TEXT_ENCODING) from error
    if not text.strip():
        raise AppError(ErrorCode.EMPTY_FILE)
    return ValidatedTextFile(
        filename=name,
        text=text,
        size_bytes=len(content),
        original_sha256=hashlib.sha256(content).hexdigest(),
    )


def validate_log_file(
    filename: str, content: bytes, *, max_bytes: int = CONTRACT_LOG_MAX_BYTES
) -> ValidatedTextFile:
    """Valida el archivo de log; el detector confirma su estructura posteriormente."""
    return _validate_file(filename, content, max_bytes=max_bytes, is_context=False)


def validate_context_file(
    filename: str, content: bytes, *, max_bytes: int = CONTRACT_CONTEXT_MAX_BYTES
) -> ValidatedTextFile:
    """Acepta Markdown libre como datos, sin renderizarlo ni descargar referencias."""
    return _validate_file(filename, content, max_bytes=max_bytes, is_context=True)


async def read_limited(
    reader: AsyncByteReader, *, max_bytes: int, is_context: bool = False
) -> bytes:
    """Lee como maximo limite+1 bytes; el propietario conserva el cierre del recurso."""
    _check_limit(max_bytes, is_context)
    chunks: list[bytes] = []
    received = 0
    while True:
        chunk = await reader.read(min(READ_CHUNK_BYTES, max_bytes + 1 - received))
        if not chunk:
            return b"".join(chunks)
        received += len(chunk)
        if received > max_bytes:
            raise AppError(_size_error(is_context))
        chunks.append(chunk)


def validate_inputs(
    log_file: tuple[str, bytes] | None,
    context_file: tuple[str, bytes] | None = None,
    *,
    application: str | None = None,
    requested_format: str | None = None,
    log_max_bytes: int = CONTRACT_LOG_MAX_BYTES,
    context_max_bytes: int = CONTRACT_CONTEXT_MAX_BYTES,
) -> ValidatedInputs:
    """Valida el conjunto completo antes del parsing; no crea analisis ni efectos externos."""
    if log_file is None:
        raise AppError(ErrorCode.MISSING_LOG_FILE)
    normalized_application = None if application is None else application.strip()
    if normalized_application is not None and (
        not 1 <= len(normalized_application) <= 120
        or "\x00" in normalized_application
        or not _is_utf8(normalized_application)
    ):
        raise AppError(ErrorCode.INVALID_FIELD)
    try:
        selected_format = (
            LogFormat.AUTO if requested_format is None else LogFormat(requested_format)
        )
    except ValueError as error:
        raise AppError(ErrorCode.INVALID_FIELD) from error
    return ValidatedInputs(
        log_file=validate_log_file(*log_file, max_bytes=log_max_bytes),
        context_file=None
        if context_file is None
        else validate_context_file(*context_file, max_bytes=context_max_bytes),
        application=normalized_application,
        requested_format=selected_format,
    )
