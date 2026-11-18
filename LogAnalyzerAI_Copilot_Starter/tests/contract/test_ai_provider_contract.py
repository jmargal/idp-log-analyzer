"""C5 nominal y adverso sin proveedor externo, SQLite, HTTP ni credenciales."""

import asyncio
import hashlib
import json
from datetime import UTC, datetime, timedelta, timezone
from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError

from app.ai.contracts import (
    MAX_RESPONSE_BYTES,
    AIInvalidResponseError,
    AINotConfiguredError,
    AIProvider,
    AIProviderError,
    AITimeoutError,
    AIUnavailableError,
    DiagnosisContent,
    DiagnosisRequest,
    build_diagnosis,
    parse_diagnosis,
)
from app.core.errors import ERROR_CATALOG, ErrorCode
from app.domain.snapshots import AnalysisSnapshot
from tests.contract.test_analysis_snapshot_contract import snapshot_data


def _request(*, with_context: bool = False) -> DiagnosisRequest:
    data = snapshot_data()
    if with_context:
        markdown = "# Contexto sintetico\nDependencia no corroborada por el log."
        data["context"] = {
            "analysis_id": data["metadata"]["id"],
            "original_filename": "contexto.md",
            "sanitized_markdown": markdown,
            "sanitized_sha256": hashlib.sha256(markdown.encode()).hexdigest(),
            "original_size_bytes": len(markdown.encode()),
            "sanitizer_version": "1.0",
            "created_at": data["metadata"]["created_at"],
        }
    snapshot = AnalysisSnapshot.model_validate(data)
    return DiagnosisRequest(
        analysis_id=snapshot.metadata.id,
        statistics=snapshot.statistics,
        groups=snapshot.groups,
        context=snapshot.context,
    )


def _content(request: DiagnosisRequest) -> dict[str, object]:
    return {
        "assessment": "EVIDENCE_FOUND",
        "summary": "Se observa un fallo; la causa requiere verificacion.",
        "hypotheses": [
            {
                "title": "Posible fallo de dependencia",
                "confidence": "LOW",
                "reasoning": "La muestra contiene un fallo, sin metricas suficientes.",
                "evidence_group_ids": [str(request.groups[0].id)],
                "context_only": False,
            }
        ],
        "recommendations": [
            {
                "priority": 1,
                "action": "Verificar las metricas de la dependencia.",
                "related_group_ids": [str(request.groups[0].id)],
            }
        ],
        "limitations": ["No hay metricas de infraestructura."],
    }


def test_nominal_content_preserves_the_public_diagnosis_fields() -> None:
    request = _request()
    original = request.model_dump_json()
    content = parse_diagnosis(json.dumps(_content(request)), request)
    generated = datetime(2026, 11, 9, 12, 0, tzinfo=UTC)
    diagnosis = build_diagnosis(
        content, request, provider="fake", model="offline", generated_at=generated
    )
    assert set(diagnosis.model_dump()) == {
        "status",
        "assessment",
        "summary",
        "used_context",
        "hypotheses",
        "recommendations",
        "limitations",
        "provider",
        "model",
        "generated_at",
        "cached",
    }
    assert diagnosis.status == "COMPLETED" and not diagnosis.cached
    assert diagnosis.provider == "fake" and diagnosis.model == "offline"
    assert diagnosis.generated_at == generated and not diagnosis.used_context
    assert diagnosis.hypotheses[0].evidence_group_ids == (request.groups[0].id,)
    assert request.model_dump_json() == original


def test_protocol_supports_an_async_offline_implementation() -> None:
    class OfflineProvider:
        name = "fake"
        model = "offline"

        async def diagnose(self, request: DiagnosisRequest) -> DiagnosisContent:
            return parse_diagnosis(json.dumps(_content(request)), request)

    provider: AIProvider = OfflineProvider()
    assert isinstance(provider, AIProvider)
    assert asyncio.run(provider.diagnose(_request())).assessment == "EVIDENCE_FOUND"


@pytest.mark.parametrize(
    "field", ["status", "cached", "generated_at", "provider", "model", "used_context", "unknown"]
)
def test_provider_cannot_supply_trusted_server_fields(field: str) -> None:
    request = _request()
    payload = {**_content(request), field: "valor ajeno"}
    with pytest.raises(AIInvalidResponseError):
        parse_diagnosis(json.dumps(payload), request)


@pytest.mark.parametrize("branch", ["hypotheses", "recommendations"])
def test_foreign_or_invented_group_ids_are_rejected(branch: str) -> None:
    request = _request()
    payload = _content(request)
    entries = payload[branch]
    assert isinstance(entries, list)
    entries[0]["evidence_group_ids" if branch == "hypotheses" else "related_group_ids"] = [
        str(uuid4())
    ]
    with pytest.raises(AIInvalidResponseError):
        parse_diagnosis(json.dumps(payload), request)


@pytest.mark.parametrize("branch", ["hypotheses", "recommendations"])
def test_repeated_references_are_rejected(branch: str) -> None:
    request = _request()
    payload = _content(request)
    entries = payload[branch]
    assert isinstance(entries, list)
    entries[0]["evidence_group_ids" if branch == "hypotheses" else "related_group_ids"] = [
        str(request.groups[0].id)
    ] * 2
    with pytest.raises(AIInvalidResponseError):
        parse_diagnosis(json.dumps(payload), request)


@pytest.mark.parametrize(
    "raw",
    ["no es JSON", "[]", "{}", "null", b"\xff", "\ud800", "x" * (MAX_RESPONSE_BYTES + 1)],
    ids=["no-json", "array", "empty", "null", "non-utf8", "surrogate", "oversized"],
)
def test_invalid_or_oversized_output_has_only_a_safe_error(raw: str | bytes) -> None:
    with pytest.raises(AIInvalidResponseError) as error:
        parse_diagnosis(raw, _request())
    assert str(error.value) == ERROR_CATALOG[ErrorCode.AI_INVALID_RESPONSE][1]
    assert error.value.code == ErrorCode.AI_INVALID_RESPONSE


@pytest.mark.parametrize(
    "changes",
    [
        {"summary": " "},
        {"summary": "a" * 4001},
        {"assessment": "CONFIRMED"},
        {"hypotheses": []},
        {"limitations": [" "]},
        {"limitations": ["x" * 2001]},
    ],
)
def test_empty_out_of_range_or_unsubstantiated_content_is_rejected(
    changes: dict[str, object],
) -> None:
    request = _request()
    with pytest.raises(AIInvalidResponseError):
        parse_diagnosis(json.dumps({**_content(request), **changes}), request)


def test_no_incidents_accepts_only_insufficient_evidence_without_invented_hypotheses() -> None:
    data = snapshot_data()
    data["groups"] = ()
    data["statistics"].update(
        issue_events=0,
        unique_issue_groups=0,
        severity_counts={
            "TRACE": 0,
            "DEBUG": 0,
            "INFO": data["statistics"]["total_events"],
            "WARN": 0,
            "ERROR": 0,
            "CRITICAL": 0,
            "UNKNOWN": 0,
        },
    )
    snapshot = AnalysisSnapshot.model_validate(data)
    request = DiagnosisRequest(
        analysis_id=snapshot.metadata.id, statistics=snapshot.statistics, groups=()
    )
    payload = {
        "assessment": "INSUFFICIENT_EVIDENCE",
        "summary": "Sin evidencia suficiente para proponer una causa.",
        "hypotheses": [],
        "recommendations": [],
        "limitations": ["Sin muestras de incidencias."],
    }
    content = parse_diagnosis(json.dumps(payload), request)
    assert content.assessment == "INSUFFICIENT_EVIDENCE" and content.hypotheses == ()
    payload["assessment"] = "EVIDENCE_FOUND"
    with pytest.raises(AIInvalidResponseError):
        parse_diagnosis(json.dumps(payload), request)


def test_requests_are_immutable_unique_and_scoped_to_one_analysis() -> None:
    request = _request()
    attributes = {
        "analysis_id": request.analysis_id,
        "statistics": request.statistics,
        "groups": request.groups,
        "context": request.context,
    }
    for field, value in [("analysis_id", uuid4()), ("groups", request.groups * 2)]:
        with pytest.raises(ValidationError):
            DiagnosisRequest.model_validate({**attributes, field: value})
    for field in attributes:
        with pytest.raises(ValidationError):
            setattr(request, field, attributes[field])


def test_hypothesis_without_observed_evidence_cannot_be_presented_as_log_supported() -> None:
    request = _request()
    payload = _content(request)
    hypotheses = payload["hypotheses"]
    assert isinstance(hypotheses, list)
    hypotheses[0]["evidence_group_ids"] = []
    for context_only in (False, True):
        hypotheses[0]["context_only"] = context_only
        with pytest.raises(AIInvalidResponseError):
            parse_diagnosis(json.dumps(payload), request)


@pytest.mark.parametrize(
    "error_type,code",
    [
        (AINotConfiguredError, ErrorCode.AI_NOT_CONFIGURED),
        (AIUnavailableError, ErrorCode.AI_PROVIDER_UNAVAILABLE),
        (AIInvalidResponseError, ErrorCode.AI_INVALID_RESPONSE),
        (AITimeoutError, ErrorCode.AI_TIMEOUT),
    ],
)
def test_provider_error_taxonomy_has_fixed_safe_messages(
    error_type: type[AIProviderError], code: ErrorCode
) -> None:
    error = error_type()
    assert error.code == code and str(error) == ERROR_CATALOG[code][1]


def test_context_only_hypothesis_remains_distinct_from_observed_evidence() -> None:
    request = _request(with_context=True)
    payload = _content(request)
    hypotheses = payload["hypotheses"]
    assert isinstance(hypotheses, list)
    hypotheses[0].update(context_only=True, evidence_group_ids=[])
    payload["assessment"] = "INSUFFICIENT_EVIDENCE"
    content = parse_diagnosis(json.dumps(payload), request)
    diagnosis = build_diagnosis(
        content, request, provider="fake", model="offline", generated_at=datetime.now(UTC)
    )
    assert diagnosis.used_context and diagnosis.hypotheses[0].context_only
    assert diagnosis.hypotheses[0].evidence_group_ids == ()
    payload["assessment"] = "EVIDENCE_FOUND"
    with pytest.raises(AIInvalidResponseError):
        parse_diagnosis(json.dumps(payload), request)
    hypotheses[0]["evidence_group_ids"] = [str(request.groups[0].id)]
    with pytest.raises(AIInvalidResponseError):
        parse_diagnosis(json.dumps(payload), request)


def test_context_from_another_analysis_is_rejected() -> None:
    request = _request(with_context=True)
    assert request.context is not None
    foreign = request.context.model_copy(update={"analysis_id": uuid4()})
    with pytest.raises(ValidationError):
        DiagnosisRequest(
            analysis_id=request.analysis_id,
            statistics=request.statistics,
            groups=request.groups,
            context=foreign,
        )


@pytest.mark.parametrize(
    "branch,field,value",
    [
        ("hypotheses", "title", ""),
        ("hypotheses", "title", "x" * 201),
        ("hypotheses", "reasoning", " "),
        ("hypotheses", "reasoning", "x" * 4001),
        ("hypotheses", "confidence", "CERTAIN"),
        ("hypotheses", "context_only", "false"),
        ("hypotheses", "evidence_group_ids", ["no-uuid"]),
        ("recommendations", "priority", 0),
        ("recommendations", "priority", 1.5),
        ("recommendations", "priority", True),
        ("recommendations", "action", " "),
        ("recommendations", "action", "x" * 2001),
    ],
    ids=[
        "title-empty",
        "title-long",
        "reason-empty",
        "reason-long",
        "confidence",
        "boolean",
        "uuid",
        "priority-zero",
        "priority-float",
        "priority-bool",
        "action-empty",
        "action-long",
    ],
)
def test_nested_fields_are_strict_and_bounded(branch: str, field: str, value: object) -> None:
    request = _request()
    payload = _content(request)
    entries = payload[branch]
    assert isinstance(entries, list)
    entries[0][field] = value
    with pytest.raises(AIInvalidResponseError):
        parse_diagnosis(json.dumps(payload), request)


@pytest.mark.parametrize(
    "branch,count", [("hypotheses", 11), ("recommendations", 21), ("limitations", 21)]
)
def test_collection_limits_are_enforced(branch: str, count: int) -> None:
    request = _request()
    payload = _content(request)
    entries = payload[branch]
    assert isinstance(entries, list)
    payload[branch] = entries * count
    with pytest.raises(AIInvalidResponseError):
        parse_diagnosis(json.dumps(payload), request)


def test_response_budget_is_measured_in_actual_utf8_bytes() -> None:
    request = _request()
    encoded = json.dumps(_content(request)).encode()
    padded = encoded + b" " * (MAX_RESPONSE_BYTES - len(encoded))
    assert parse_diagnosis(padded, request).assessment == "EVIDENCE_FOUND"
    with pytest.raises(AIInvalidResponseError):
        parse_diagnosis(padded + b" ", request)
    with pytest.raises(AIInvalidResponseError):
        parse_diagnosis("\u00e1" * (MAX_RESPONSE_BYTES // 2 + 1), request)


def test_completion_revalidates_references_and_keeps_operational_time_in_utc() -> None:
    request = _request()
    content = parse_diagnosis(json.dumps(_content(request)), request)
    instant = datetime(2026, 11, 9, 14, tzinfo=timezone(timedelta(hours=2)))
    diagnosis = build_diagnosis(
        content, request, provider="fake", model="offline", generated_at=instant
    )
    assert diagnosis.generated_at == datetime(2026, 11, 9, 12, tzinfo=UTC)
    assert diagnosis.generated_at.utcoffset() == timedelta(0)
    with pytest.raises(ValueError):
        build_diagnosis(
            content,
            request,
            provider="fake",
            model="offline",
            generated_at=instant.replace(tzinfo=None),
        )
    unrelated = DiagnosisRequest(
        analysis_id=request.analysis_id, statistics=request.statistics, groups=()
    )
    with pytest.raises(AIInvalidResponseError):
        build_diagnosis(content, unrelated, provider="fake", model="offline", generated_at=instant)


def test_invalid_content_cannot_bypass_the_safe_error_on_completion() -> None:
    request = _request()
    content = parse_diagnosis(json.dumps(_content(request)), request)
    forged = content.model_copy(update={"summary": ""})
    with pytest.raises(AIInvalidResponseError) as error:
        build_diagnosis(
            forged, request, provider="fake", model="offline", generated_at=datetime.now(UTC)
        )
    assert str(error.value) == ERROR_CATALOG[ErrorCode.AI_INVALID_RESPONSE][1]


def test_request_requires_a_canonical_v4_analysis_identity() -> None:
    request = _request()
    with pytest.raises(ValidationError):
        DiagnosisRequest(
            analysis_id=UUID("00000000-0000-1000-8000-000000000001"),
            statistics=request.statistics,
            groups=(),
        )
