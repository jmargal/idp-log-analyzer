"""Seleccion explicita del proveedor y respaldo opcional bajo demanda."""

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Protocol

from app.ai.contracts import (
    AINotConfiguredError,
    AIProvider,
    AITimeoutError,
    AIUnavailableError,
    DiagnosisContent,
    DiagnosisRequest,
    FollowUpAnswer,
    FollowUpProvider,
    FollowUpRequest,
)
from app.ai.fake import FakeAIProvider
from app.ai.gemini import GeminiProvider
from app.ai.openai import OpenAIProvider
from app.ai.telemetry import ai_call_scope, log_fallback_selected
from app.core.config import Settings

FAILOVER_TIMEOUT_SHARE = 0.45


class _CombinedProvider(AIProvider, FollowUpProvider, Protocol):
    pass


@dataclass(slots=True)
class _FailoverProvider:
    primary: _CombinedProvider
    fallback_factory: Callable[[], _CombinedProvider]
    active: _CombinedProvider = field(init=False)

    def __post_init__(self) -> None:
        self.active = self.primary

    @property
    def name(self) -> str:
        return self.active.name

    @property
    def model(self) -> str:
        return self.active.model

    async def diagnose(self, request: DiagnosisRequest) -> DiagnosisContent:
        with ai_call_scope():
            self.active = self.primary
            try:
                return await self.primary.diagnose(request)
            except AITimeoutError as error:
                fallback_reason = error.code.value
            except AIUnavailableError as error:
                if not error.fallback_allowed:
                    raise
                fallback_reason = error.code.value
            log_fallback_selected(
                primary=self.primary.name,
                fallback="openai",
                reason=fallback_reason,
            )
            fallback = self.fallback_factory()
            content = await fallback.diagnose(request)
            self.active = fallback
            return content

    async def ask_follow_up(self, request: FollowUpRequest) -> FollowUpAnswer:
        with ai_call_scope():
            self.active = self.primary
            try:
                return await self.primary.ask_follow_up(request)
            except AITimeoutError as error:
                fallback_reason = error.code.value
            except AIUnavailableError as error:
                if not error.fallback_allowed:
                    raise
                fallback_reason = error.code.value
            log_fallback_selected(
                primary=self.primary.name,
                fallback="openai",
                reason=fallback_reason,
            )
            fallback = self.fallback_factory()
            answer = await fallback.ask_follow_up(request)
            self.active = fallback
            return answer


def _create_openai_fallback(settings: Settings) -> OpenAIProvider:
    if settings.ai_fallback_api_key is None or not settings.ai_fallback_model:
        raise AINotConfiguredError()
    return OpenAIProvider(
        api_key=settings.ai_fallback_api_key,
        model=settings.ai_fallback_model.strip(),
        timeout_seconds=settings.ai_timeout_seconds * FAILOVER_TIMEOUT_SHARE,
        max_output_tokens=settings.ai_max_output_tokens,
    )


def create_ai_provider(settings: Settings) -> _CombinedProvider:
    """Construye un adaptador solo cuando el usuario solicita una operacion de IA."""
    if settings.ai_provider == "fake":
        return FakeAIProvider()
    if settings.ai_provider == "gemini" and settings.ai_api_key is not None and settings.ai_model:
        fallback_enabled = settings.ai_fallback_provider == "openai"
        provider_timeout = settings.ai_timeout_seconds
        if fallback_enabled:
            provider_timeout *= FAILOVER_TIMEOUT_SHARE
        primary = GeminiProvider(
            api_key=settings.ai_api_key,
            model=settings.ai_model.strip(),
            timeout_seconds=provider_timeout,
            max_output_tokens=settings.ai_max_output_tokens,
        )
        if fallback_enabled:
            return _FailoverProvider(
                primary=primary,
                fallback_factory=lambda: _create_openai_fallback(settings),
            )
        return primary
    raise AINotConfiguredError()


def create_follow_up_provider(settings: Settings) -> FollowUpProvider:
    """Construye el proveedor de seguimiento sin alterar el contrato C5 de diagnostico."""
    provider = create_ai_provider(settings)
    if not isinstance(provider, FollowUpProvider):
        raise AINotConfiguredError()
    return provider
