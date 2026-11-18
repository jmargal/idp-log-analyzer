"""Limites reales de JSON antes de su parsing, tambien con transferencia por fragmentos."""

from starlette.requests import Request
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.api.exception_handlers import _error_response
from app.core.errors import ERROR_CATALOG, ErrorCode


class AccountBodyLimitMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        path = scope.get("path", "")
        limits = {"/api/v1/auth": 4096, "/api/v1/applications": 16384, "/api/v1/contexts": 131072}
        limit = next(
            (
                size
                for prefix, size in limits.items()
                if path == prefix or path.startswith(prefix + "/")
            ),
            None,
        )
        if scope["type"] != "http" or scope.get("method") not in {"POST", "PUT"} or limit is None:
            await self.app(scope, receive, send)
            return
        chunks: list[bytes] = []
        size = 0
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            chunk = message.get("body", b"")
            size += len(chunk)
            if size > limit:
                code = ErrorCode.REQUEST_TOO_LARGE
                status, text = ERROR_CATALOG[code]
                response = _error_response(Request(scope), status, code, text, {})
                await response(scope, receive, send)
                return
            chunks.append(chunk)
            if not message.get("more_body", False):
                break
        delivered = False

        async def replay() -> Message:
            nonlocal delivered
            if not delivered:
                delivered = True
                return {"type": "http.request", "body": b"".join(chunks), "more_body": False}
            return await receive()

        await self.app(scope, replay, send)
