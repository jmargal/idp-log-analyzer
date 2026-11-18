"""Preguntas explicitas y efimeras sobre un diagnostico ya guardado."""

import asyncio
from collections.abc import Callable
from uuid import UUID

from app.ai.contracts import (
    AIProviderError,
    FollowUpAnswer,
    FollowUpProvider,
    FollowUpRequest,
    FollowUpTurn,
)
from app.ai.providers import create_follow_up_provider
from app.core.config import Settings
from app.core.errors import AppError, ErrorCode
from app.domain.persistence import PersistenceGateway
from app.schemas.analyses import ReportDTO
from app.security.sanitization import sanitize_text
from app.services.queries import get_report


async def ask_about_report(
    analysis_id: UUID,
    *,
    question: str,
    history: tuple[FollowUpTurn, ...],
    gateway: PersistenceGateway,
    settings: Settings,
    provider_factory: Callable[[Settings], FollowUpProvider] = create_follow_up_provider,
) -> FollowUpAnswer:
    report: ReportDTO = get_report(analysis_id, gateway)
    if report.diagnosis_status != "COMPLETED" or report.diagnosis is None:
        raise AppError(ErrorCode.DIAGNOSIS_REQUIRED)
    try:
        safe_question = sanitize_text(question, max_chars=1200).text
        safe_history = tuple(
            FollowUpTurn(role=turn.role, content=sanitize_text(turn.content, max_chars=4000).text)
            for turn in history
        )
        request = FollowUpRequest(question=safe_question, history=safe_history, report=report)
        provider = provider_factory(settings)
        async with asyncio.timeout(settings.ai_timeout_seconds):
            answer = await provider.ask_follow_up(request)
        return FollowUpAnswer(answer=sanitize_text(answer.answer, max_chars=4000).text)
    except AIProviderError as error:
        raise AppError(error.code) from None
    except TimeoutError:
        raise AppError(ErrorCode.AI_TIMEOUT) from None
