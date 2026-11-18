"""T27: diagnostico explicito con cache y transacciones separadas del proveedor."""

import asyncio
import json
import logging
from collections.abc import Callable
from datetime import UTC, datetime
from time import perf_counter
from uuid import UUID

from app.ai.contracts import (
    AIInvalidResponseError,
    AIProvider,
    AIProviderError,
    AITimeoutError,
    AIUnavailableError,
    DiagnosisContent,
    DiagnosisRequest,
    build_diagnosis,
    parse_diagnosis,
)
from app.ai.evidence import prepare_diagnosis_request
from app.ai.providers import create_ai_provider
from app.ai.telemetry import ai_call_scope
from app.core.config import Settings
from app.core.errors import AppError, ErrorCode
from app.domain.persistence import (
    DiagnosisClaim,
    DiagnosisGateway,
    DiagnosisInProgressError,
    PersistenceError,
    StoredDiagnosis,
)
from app.schemas.analyses import DiagnosisDTO
from app.security.sanitization import sanitize_text
from app.services.queries import completed_diagnosis

logger = logging.getLogger(__name__)


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _safe_content(content: DiagnosisContent, request: DiagnosisRequest) -> DiagnosisContent:
    try:
        validated = DiagnosisContent.model_validate(content)
    except ValueError:
        raise AIInvalidResponseError() from None
    validated = parse_diagnosis(validated.model_dump_json(), request)
    payload = validated.model_dump(mode="json")
    payload["summary"] = sanitize_text(validated.summary, max_chars=4000).text
    for hypothesis in payload["hypotheses"]:
        hypothesis["title"] = sanitize_text(hypothesis["title"], max_chars=200).text
        hypothesis["reasoning"] = sanitize_text(hypothesis["reasoning"], max_chars=4000).text
    for recommendation in payload["recommendations"]:
        recommendation["action"] = sanitize_text(recommendation["action"], max_chars=2000).text
    payload["limitations"] = [
        sanitize_text(item, max_chars=2000).text for item in validated.limitations
    ]
    return parse_diagnosis(json.dumps(payload), request)


async def _invoke(
    provider: AIProvider, request: DiagnosisRequest, timeout: float
) -> DiagnosisContent:
    with ai_call_scope() as call_id:
        started = perf_counter()
        try:
            async with asyncio.timeout(timeout):
                content = await provider.diagnose(request)
        except AIProviderError as error:
            logger.warning(
                "ai_diagnosis_finished call_id=%s outcome=error error_code=%s stage=%s "
                "upstream_status=%s duration_ms=%.3f",
                call_id,
                error.code.value,
                error.stage,
                error.upstream_status if error.upstream_status is not None else "none",
                (perf_counter() - started) * 1000,
            )
            raise
        except TimeoutError:
            timeout_error = AITimeoutError(stage="total_timeout")
            logger.warning(
                "ai_diagnosis_finished call_id=%s outcome=error error_code=%s stage=%s "
                "duration_ms=%.3f",
                call_id,
                timeout_error.code.value,
                timeout_error.stage,
                (perf_counter() - started) * 1000,
            )
            raise timeout_error from None
        except Exception as error:
            unavailable = AIUnavailableError(stage="provider_execution")
            logger.warning(
                "ai_diagnosis_finished call_id=%s outcome=error error_code=%s stage=%s "
                "error_type=%s duration_ms=%.3f",
                call_id,
                unavailable.code.value,
                unavailable.stage,
                type(error).__name__,
                (perf_counter() - started) * 1000,
            )
            raise unavailable from None
        logger.info(
            "ai_diagnosis_finished call_id=%s outcome=completed provider=%s model=%s "
            "duration_ms=%.3f",
            call_id,
            provider.name,
            provider.model,
            (perf_counter() - started) * 1000,
        )
        return content


def _fail(gateway: DiagnosisGateway, claim: DiagnosisClaim, code: ErrorCode) -> None:
    if not gateway.fail_diagnosis(claim, error_code=code.value, updated_at=_utc_now()):
        raise PersistenceError("No se pudo finalizar el intento de diagnostico.")


async def diagnose_analysis(
    analysis_id: UUID,
    *,
    gateway: DiagnosisGateway,
    settings: Settings,
    force: bool = False,
    provider_factory: Callable[[Settings], AIProvider] = create_ai_provider,
    clock: Callable[[], datetime] = _utc_now,
) -> DiagnosisDTO:
    """Orquestar C5 sin dejar una conexion abierta durante ninguna espera externa."""
    try:
        claim = gateway.begin_diagnosis(analysis_id, force=force, requested_at=clock())
    except DiagnosisInProgressError:
        raise AppError(ErrorCode.DIAGNOSIS_IN_PROGRESS) from None
    except PersistenceError:
        raise AppError(ErrorCode.PERSISTENCE_ERROR) from None
    if claim is None:
        raise AppError(ErrorCode.ANALYSIS_NOT_FOUND)
    if isinstance(claim, StoredDiagnosis):
        try:
            snapshot = gateway.get(analysis_id)
            if snapshot is None:
                raise PersistenceError("El analisis ya no esta disponible.")
            return completed_diagnosis(claim, snapshot)
        except PersistenceError:
            raise AppError(ErrorCode.PERSISTENCE_ERROR) from None
    try:
        snapshot = gateway.get(analysis_id)
        if snapshot is None:
            raise PersistenceError("El analisis ya no esta disponible.")
        request = prepare_diagnosis_request(snapshot, max_groups=settings.ai_max_groups)
        provider = provider_factory(settings)
        content = _safe_content(
            await _invoke(provider, request, settings.ai_timeout_seconds), request
        )
        diagnosis = build_diagnosis(
            content,
            request,
            provider=sanitize_text(provider.name, max_chars=100).text,
            model=sanitize_text(provider.model, max_chars=200).text,
            generated_at=max(clock(), claim.requested_at),
        )
        if not gateway.complete_diagnosis(
            claim,
            StoredDiagnosis(
                status="COMPLETED",
                used_context=diagnosis.used_context,
                generated_at=diagnosis.generated_at,
                last_error_code=None,
                result=diagnosis.model_dump(mode="json"),
                provider=diagnosis.provider,
                model=diagnosis.model,
            ),
        ):
            raise PersistenceError("No se pudo finalizar el intento de diagnostico.")
        return diagnosis
    except asyncio.CancelledError:
        try:
            _fail(gateway, claim, ErrorCode.AI_PROVIDER_UNAVAILABLE)
        except PersistenceError:
            logger.warning("No se pudo registrar la cancelacion del diagnostico.")
        raise
    except (AIProviderError, PersistenceError) as error:
        code = error.code if isinstance(error, AIProviderError) else ErrorCode.PERSISTENCE_ERROR
        try:
            _fail(gateway, claim, code)
        except PersistenceError:
            raise AppError(ErrorCode.PERSISTENCE_ERROR) from None
        raise AppError(code) from None
    except Exception:
        try:
            _fail(gateway, claim, ErrorCode.INTERNAL_ERROR)
        except PersistenceError:
            raise AppError(ErrorCode.PERSISTENCE_ERROR) from None
        raise AppError(ErrorCode.INTERNAL_ERROR) from None
