"""Telemetria de llamadas IA sin prompts, respuestas ni credenciales."""

import asyncio
import logging
from collections.abc import Callable, Coroutine, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from functools import wraps
from time import perf_counter
from typing import Any, Concatenate, ParamSpec, Protocol, TypeVar
from uuid import uuid4

from app.ai.contracts import AIProviderError

logger = logging.getLogger("app.ai.calls")
_call_id: ContextVar[str | None] = ContextVar("ai_call_id", default=None)


class _TelemetryProvider(Protocol):
    @property
    def name(self) -> str: ...

    @property
    def model(self) -> str: ...


ProviderT = TypeVar("ProviderT", bound=_TelemetryProvider)
ParametersT = ParamSpec("ParametersT")
ResultT = TypeVar("ResultT")


@contextmanager
def ai_call_scope() -> Iterator[str]:
    current = _call_id.get()
    if current is not None:
        yield current
        return
    call_id = str(uuid4())
    token = _call_id.set(call_id)
    try:
        yield call_id
    finally:
        _call_id.reset(token)


def log_fallback_selected(*, primary: str, fallback: str, reason: str) -> None:
    call_id = _call_id.get()
    logger.warning(
        "ai_fallback_selected call_id=%s primary=%s fallback=%s reason=%s",
        call_id or "unscoped",
        primary,
        fallback,
        reason,
    )


def log_provider_call(
    method: Callable[Concatenate[ProviderT, ParametersT], Coroutine[Any, Any, ResultT]],
) -> Callable[Concatenate[ProviderT, ParametersT], Coroutine[Any, Any, ResultT]]:
    @wraps(method)
    async def logged_call(
        provider: ProviderT, /, *args: ParametersT.args, **kwargs: ParametersT.kwargs
    ) -> ResultT:
        with ai_call_scope() as call_id:
            started = perf_counter()
            logger.info(
                "ai_provider_call_started call_id=%s provider=%s model=%s",
                call_id,
                provider.name,
                provider.model,
            )
            try:
                result = await method(provider, *args, **kwargs)
            except AIProviderError as error:
                logger.warning(
                    "ai_provider_call_failed call_id=%s provider=%s model=%s duration_ms=%.3f "
                    "error_code=%s stage=%s upstream_status=%s",
                    call_id,
                    provider.name,
                    provider.model,
                    (perf_counter() - started) * 1000,
                    error.code.value,
                    error.stage,
                    error.upstream_status if error.upstream_status is not None else "none",
                )
                raise
            except asyncio.CancelledError:
                logger.warning(
                    "ai_provider_call_cancelled call_id=%s provider=%s model=%s duration_ms=%.3f",
                    call_id,
                    provider.name,
                    provider.model,
                    (perf_counter() - started) * 1000,
                )
                raise
            except Exception as error:
                logger.error(
                    "ai_provider_call_failed call_id=%s provider=%s model=%s duration_ms=%.3f "
                    "error_type=%s",
                    call_id,
                    provider.name,
                    provider.model,
                    (perf_counter() - started) * 1000,
                    type(error).__name__,
                )
                raise
            logger.info(
                "ai_provider_call_completed call_id=%s provider=%s model=%s "
                "duration_ms=%.3f upstream_status=200",
                call_id,
                provider.name,
                provider.model,
                (perf_counter() - started) * 1000,
            )
            return result

    return logged_call
