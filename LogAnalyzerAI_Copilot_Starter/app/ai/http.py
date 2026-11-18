"""Lectura HTTP acotada para los proveedores externos de diagnostico."""

import httpx

from app.ai.contracts import AIInvalidResponseError, AIUnavailableError

MAX_HTTP_RESPONSE_BYTES = 262_144


async def read_json_response(response: httpx.Response) -> bytes:
    if response.status_code != 200:
        fallback_allowed = response.status_code in {408, 429} or response.status_code >= 500
        raise AIUnavailableError(
            fallback_allowed=fallback_allowed,
            stage="upstream_http",
            upstream_status=response.status_code,
        )
    media_type = response.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    if media_type != "application/json":
        raise AIInvalidResponseError(
            stage="response_content_type", upstream_status=response.status_code
        )
    if response.headers.get("content-encoding", "identity").lower() != "identity":
        raise AIInvalidResponseError(
            stage="response_content_encoding", upstream_status=response.status_code
        )
    declared_size = response.headers.get("content-length")
    if declared_size is not None:
        try:
            size = int(declared_size)
        except ValueError:
            raise AIInvalidResponseError(
                stage="response_content_length", upstream_status=response.status_code
            ) from None
        if not 0 <= size <= MAX_HTTP_RESPONSE_BYTES:
            raise AIInvalidResponseError(
                stage="response_size", upstream_status=response.status_code
            )
    body = bytearray()
    async for chunk in response.aiter_bytes(chunk_size=4096):
        if len(body) + len(chunk) > MAX_HTTP_RESPONSE_BYTES:
            raise AIInvalidResponseError(
                stage="response_size", upstream_status=response.status_code
            )
        body.extend(chunk)
    return bytes(body)
