"""Fallback OpenAI interceptado y sujeto al contrato C5, sin red ni claves reales."""

import asyncio
import hashlib
import json
import logging
import re
import socket
from collections.abc import Callable
from typing import Never

import httpx
import pytest
from pydantic import SecretStr

from app.ai.contracts import (
    AIInvalidResponseError,
    AINotConfiguredError,
    AIProvider,
    AITimeoutError,
    AIUnavailableError,
    DiagnosisContent,
    DiagnosisRequest,
    FollowUpAnswer,
    FollowUpRequest,
)
from app.ai.evidence import prepare_diagnosis_request
from app.ai.fake import FakeAIProvider
from app.ai.openai import OPENAI_CHAT_COMPLETIONS_URL, OpenAIProvider
from app.ai.prompts import build_prompt
from app.ai.providers import (
    FAILOVER_TIMEOUT_SHARE,
    _FailoverProvider,
    create_ai_provider,
    create_follow_up_provider,
)
from app.ai.telemetry import log_provider_call
from app.core.config import Settings
from app.domain.snapshots import AnalysisSnapshot
from app.services.diagnosis import _invoke
from tests.contract.test_analysis_snapshot_contract import snapshot_data
from tests.unit.test_ai_followup import _report

TEST_KEY = "synthetic-openai-key-not-a-real-credential"


@pytest.fixture(autouse=True)
def no_real_network(monkeypatch: pytest.MonkeyPatch) -> None:
    async def forbidden(*args: object, **kwargs: object) -> Never:
        raise AssertionError("La prueba OpenAI debe interceptar el transporte HTTP externo.")

    def forbidden_dns(*args: object, **kwargs: object) -> Never:
        raise AssertionError("La prueba OpenAI no puede resolver DNS real.")

    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden_dns)


def _request() -> DiagnosisRequest:
    data = snapshot_data()
    markdown = "# Contexto sintetico\npassword=synthetic-context-secret"
    data["context"] = {
        "analysis_id": data["metadata"]["id"],
        "original_filename": "contexto.md",
        "sanitized_markdown": markdown,
        "sanitized_sha256": hashlib.sha256(markdown.encode()).hexdigest(),
        "original_size_bytes": len(markdown.encode()),
        "sanitizer_version": "1.1",
        "created_at": data["metadata"]["created_at"],
    }
    return prepare_diagnosis_request(AnalysisSnapshot.model_validate(data))


def _completion(request: DiagnosisRequest) -> dict[str, object]:
    content = asyncio.run(FakeAIProvider().diagnose(request))
    return {
        "choices": [
            {
                "finish_reason": "stop",
                "message": {
                    "role": "assistant",
                    "content": content.model_dump_json(),
                    "refusal": None,
                },
            }
        ]
    }


def _provider(handler: Callable[[httpx.Request], httpx.Response]) -> OpenAIProvider:
    return OpenAIProvider(
        api_key=SecretStr(TEST_KEY),
        model="synthetic-model",
        transport=httpx.MockTransport(handler),
    )


def _follow_up_request() -> FollowUpRequest:
    _, report = _report()
    return FollowUpRequest(question="¿Qué indica el informe?", report=report)


def test_openai_sends_only_prepared_schema_constrained_evidence() -> None:
    request = _request()
    response_body = _completion(request)
    prompt = build_prompt(request)
    calls: list[httpx.Request] = []

    def handler(http_request: httpx.Request) -> httpx.Response:
        calls.append(http_request)
        assert http_request.method == "POST"
        assert str(http_request.url) == OPENAI_CHAT_COMPLETIONS_URL
        assert http_request.headers["authorization"] == f"Bearer {TEST_KEY}"
        assert http_request.headers["accept-encoding"] == "identity"
        payload = json.loads(http_request.content)
        assert payload["model"] == "synthetic-model"
        assert payload["messages"] == [
            {"role": "system", "content": prompt.system},
            {"role": "user", "content": prompt.user},
        ]
        assert payload["response_format"] == {
            "type": "json_schema",
            "json_schema": {
                "name": "diagnosis",
                "strict": True,
                "schema": DiagnosisContent.model_json_schema(),
            },
        }
        assert payload["tools"] == [] and payload["tool_choice"] == "none"
        assert payload["store"] is False and payload["stream"] is False and payload["n"] == 1
        assert TEST_KEY not in str(http_request.url) + http_request.content.decode()
        assert "synthetic-context-secret" not in http_request.content.decode()
        assert http_request.extensions["timeout"] == dict.fromkeys(
            ("connect", "read", "write", "pool"), 250
        )
        return httpx.Response(200, json=response_body)

    provider = _provider(handler)
    result = asyncio.run(provider.diagnose(request))
    assert isinstance(provider, AIProvider) and provider.name == "openai"
    assert provider.model == "synthetic-model" and result.assessment == "EVIDENCE_FOUND"
    assert len(calls) == 1 and TEST_KEY not in repr(provider)


@pytest.mark.parametrize("status", [301, 302, 400, 401, 403, 404, 429, 500, 503])
def test_http_errors_are_safe_and_classify_only_transient_fallbacks(
    status: int, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, logger="app.ai.calls")
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(status, json={"error": TEST_KEY})

    with pytest.raises(AIUnavailableError) as error:
        asyncio.run(_provider(handler).diagnose(_request()))
    assert len(calls) == 1 and TEST_KEY not in str(error.value)
    assert error.value.fallback_allowed is (status in {429, 500, 503})
    assert "provider=openai" in caplog.text and f"upstream_status={status}" in caplog.text
    assert "stage=upstream_http" in caplog.text and TEST_KEY not in caplog.text


def test_call_logging_records_safe_stage_and_status_without_response_content(
    caplog: pytest.LogCaptureFixture,
) -> None:
    response_marker = "synthetic-response-secret-marker"
    caplog.set_level(logging.INFO, logger="app.ai.calls")
    invalid_content = json.dumps({"summary": response_marker})
    body = {
        "choices": [
            {
                "finish_reason": "stop",
                "message": {"role": "assistant", "content": invalid_content},
            }
        ]
    }

    with pytest.raises(AIInvalidResponseError):
        asyncio.run(_provider(lambda request: httpx.Response(200, json=body)).diagnose(_request()))

    assert "ai_provider_call_started" in caplog.text
    assert "ai_provider_call_failed" in caplog.text
    assert "provider=openai" in caplog.text and "model=synthetic-model" in caplog.text
    assert "error_code=AI_INVALID_RESPONSE" in caplog.text
    assert "stage=c5_validation" in caplog.text and "upstream_status=200" in caplog.text
    assert "call_id=" in caplog.text and "duration_ms=" in caplog.text
    assert response_marker not in caplog.text and TEST_KEY not in caplog.text
    assert "synthetic-context-secret" not in caplog.text


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"choices": []},
        {
            "choices": [
                {
                    "finish_reason": "length",
                    "message": {"role": "assistant", "content": "{}"},
                }
            ]
        },
        {
            "choices": [
                {
                    "finish_reason": "stop",
                    "message": {"role": "assistant", "content": "{}", "refusal": "blocked"},
                }
            ]
        },
        {
            "choices": [
                {
                    "finish_reason": "stop",
                    "message": {
                        "role": "assistant",
                        "content": "{}",
                        "tool_calls": [{"id": "synthetic"}],
                    },
                }
            ]
        },
        {"choices": [{"finish_reason": "stop", "message": {"role": "user", "content": "{}"}}]},
    ],
)
def test_invalid_or_refused_completion_never_becomes_a_diagnosis(
    body: dict[str, object],
) -> None:
    with pytest.raises(AIInvalidResponseError):
        asyncio.run(_provider(lambda request: httpx.Response(200, json=body)).diagnose(_request()))


class _ScriptedProvider:
    def __init__(
        self,
        name: str,
        model: str,
        content: DiagnosisContent | None = None,
        error: Exception | None = None,
    ) -> None:
        self.name = name
        self.model = model
        self.content = content
        self.error = error
        self.calls = 0

    @log_provider_call
    async def diagnose(self, request: DiagnosisRequest) -> DiagnosisContent:
        self.calls += 1
        if self.error is not None:
            raise self.error
        assert self.content is not None
        return self.content

    async def ask_follow_up(self, request: FollowUpRequest) -> FollowUpAnswer:
        self.calls += 1
        if self.error is not None:
            raise self.error
        return FollowUpAnswer(answer="Respuesta sintetica de fallback.")


def test_fallback_is_lazy_and_metadata_tracks_the_provider_that_succeeded(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO, logger="app.ai.calls")
    request = _request()
    content = asyncio.run(FakeAIProvider().diagnose(request))
    primary = _ScriptedProvider("gemini", "primary-model", error=AIUnavailableError())
    fallback = _ScriptedProvider("openai", "fallback-model", content=content)
    phase_timeouts: dict[str, float] = {}
    settings = Settings(
        _env_file=None,
        ai_provider="gemini",
        ai_api_key=SecretStr("synthetic-gemini-key"),
        ai_model="primary-model",
        ai_fallback_provider="openai",
        ai_fallback_api_key=SecretStr(TEST_KEY),
        ai_fallback_model="fallback-model",
    )

    def build_gemini(
        *, api_key: SecretStr, model: str, timeout_seconds: float, max_output_tokens: int
    ) -> _ScriptedProvider:
        phase_timeouts["gemini"] = timeout_seconds
        return primary

    def build_openai(
        *, api_key: SecretStr, model: str, timeout_seconds: float, max_output_tokens: int
    ) -> _ScriptedProvider:
        phase_timeouts["openai"] = timeout_seconds
        return fallback

    monkeypatch.setattr("app.ai.providers.GeminiProvider", build_gemini)
    monkeypatch.setattr("app.ai.providers.OpenAIProvider", build_openai)
    provider = create_ai_provider(settings)
    assert provider.name == "gemini" and primary.calls == fallback.calls == 0
    result = asyncio.run(_invoke(provider, request, timeout=settings.ai_timeout_seconds))
    assert result.assessment == "EVIDENCE_FOUND"
    assert primary.calls == fallback.calls == 1
    assert provider.name == "openai" and provider.model == "fallback-model"
    assert phase_timeouts == {
        "gemini": 250 * FAILOVER_TIMEOUT_SHARE,
        "openai": 250 * FAILOVER_TIMEOUT_SHARE,
    }
    messages = [record.getMessage() for record in caplog.records]
    identifiers = {
        match.group(1)
        for message in messages
        if (match := re.search(r"call_id=([0-9a-f-]{36})", message)) is not None
    }
    assert len(identifiers) == 1
    assert any("ai_fallback_selected" in message for message in messages)
    assert any(
        "ai_diagnosis_finished" in message and "outcome=completed provider=openai" in message
        for message in messages
    )
    assert TEST_KEY not in caplog.text and "synthetic-context-secret" not in caplog.text


def test_gemini_phase_timeout_invokes_openai_with_remaining_budget() -> None:
    request = _request()
    content = asyncio.run(FakeAIProvider().diagnose(request))
    primary = _ScriptedProvider("gemini", "primary-model", error=AITimeoutError())
    fallback = _ScriptedProvider("openai", "fallback-model", content=content)
    provider = _FailoverProvider(primary=primary, fallback_factory=lambda: fallback)
    result = asyncio.run(_invoke(provider, request, timeout=1.0))
    assert result.assessment == "EVIDENCE_FOUND"
    assert primary.calls == fallback.calls == 1
    assert provider.name == "openai" and provider.model == "fallback-model"


@pytest.mark.parametrize(
    "error",
    [AITimeoutError(), AIUnavailableError()],
    ids=["timeout", "transient-unavailable"],
)
def test_follow_up_invokes_openai_after_transient_gemini_failure(
    caplog: pytest.LogCaptureFixture, error: Exception
) -> None:
    caplog.set_level(logging.INFO, logger="app.ai.calls")
    request = _follow_up_request()
    primary = _ScriptedProvider("gemini", "primary-model", error=error)
    fallback = _ScriptedProvider("openai", "fallback-model")
    provider = _FailoverProvider(primary=primary, fallback_factory=lambda: fallback)

    answer = asyncio.run(provider.ask_follow_up(request))

    assert answer.answer == "Respuesta sintetica de fallback."
    assert primary.calls == fallback.calls == 1
    assert provider.name == "openai" and provider.model == "fallback-model"
    assert "ai_fallback_selected" in caplog.text
    assert "primary=gemini" in caplog.text and "fallback=openai" in caplog.text


@pytest.mark.parametrize(
    "error",
    [AIInvalidResponseError(), AIUnavailableError(fallback_allowed=False)],
)
def test_follow_up_non_transient_gemini_failure_does_not_invoke_openai(
    error: Exception,
) -> None:
    request = _follow_up_request()
    primary = _ScriptedProvider("gemini", "primary-model", error=error)
    fallback = _ScriptedProvider("openai", "fallback-model")
    provider = _FailoverProvider(primary=primary, fallback_factory=lambda: fallback)

    with pytest.raises(type(error)):
        asyncio.run(provider.ask_follow_up(request))

    assert primary.calls == 1 and fallback.calls == 0
    assert provider.name == "gemini"


def test_follow_up_error_from_openai_is_propagated_without_success_metadata() -> None:
    request = _follow_up_request()
    primary = _ScriptedProvider("gemini", "primary-model", error=AITimeoutError())
    fallback = _ScriptedProvider(
        "openai", "fallback-model", error=AIInvalidResponseError(stage="c5_validation")
    )
    provider = _FailoverProvider(primary=primary, fallback_factory=lambda: fallback)

    with pytest.raises(AIInvalidResponseError) as failure:
        asyncio.run(provider.ask_follow_up(request))

    assert failure.value.stage == "c5_validation"
    assert primary.calls == fallback.calls == 1
    assert provider.name == "gemini" and provider.model == "primary-model"


def test_follow_up_factory_reports_missing_openai_fallback_as_not_configured(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    request = _follow_up_request()
    primary = _ScriptedProvider("gemini", "primary-model", error=AIUnavailableError())
    settings = Settings(
        _env_file=None,
        ai_provider="gemini",
        ai_api_key=SecretStr("synthetic-gemini-key"),
        ai_model="primary-model",
        ai_fallback_provider="openai",
        ai_fallback_model="fallback-model",
    )
    monkeypatch.setattr("app.ai.providers.GeminiProvider", lambda **kwargs: primary)
    provider = create_ai_provider(settings)

    with pytest.raises(AINotConfiguredError):
        asyncio.run(provider.ask_follow_up(request))

    assert primary.calls == 1


def test_follow_up_factory_selects_fake_without_configuration() -> None:
    provider = create_follow_up_provider(Settings(_env_file=None, ai_provider="fake"))

    assert isinstance(provider, FakeAIProvider)
    assert provider.name == "fake"


def test_follow_up_factory_rejects_disabled_provider() -> None:
    with pytest.raises(AINotConfiguredError):
        create_follow_up_provider(Settings(_env_file=None, ai_provider="disabled"))


def test_follow_up_factory_selects_gemini_without_creating_fallback(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    primary = _ScriptedProvider("gemini", "primary-model")
    settings = Settings(
        _env_file=None,
        ai_provider="gemini",
        ai_api_key=SecretStr("synthetic-gemini-key"),
        ai_model="primary-model",
    )
    monkeypatch.setattr("app.ai.providers.GeminiProvider", lambda **kwargs: primary)

    provider = create_follow_up_provider(settings)

    assert provider is primary


def test_follow_up_factory_rejects_provider_without_follow_up_protocol(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("app.ai.providers.create_ai_provider", lambda settings: object())

    with pytest.raises(AINotConfiguredError):
        create_follow_up_provider(Settings(_env_file=None, ai_provider="fake"))


@pytest.mark.parametrize(
    "error",
    [
        AIInvalidResponseError(),
        AIUnavailableError(fallback_allowed=False),
    ],
)
def test_non_availability_errors_never_invoke_fallback(
    monkeypatch: pytest.MonkeyPatch, error: Exception
) -> None:
    request = _request()
    primary = _ScriptedProvider("gemini", "primary-model", error=error)
    fallback = _ScriptedProvider(
        "openai", "fallback-model", content=asyncio.run(FakeAIProvider().diagnose(request))
    )
    settings = Settings(
        _env_file=None,
        ai_provider="gemini",
        ai_api_key=SecretStr("synthetic-gemini-key"),
        ai_model="primary-model",
        ai_fallback_provider="openai",
        ai_fallback_api_key=SecretStr(TEST_KEY),
        ai_fallback_model="fallback-model",
    )
    monkeypatch.setattr("app.ai.providers.GeminiProvider", lambda **kwargs: primary)
    monkeypatch.setattr("app.ai.providers.OpenAIProvider", lambda **kwargs: fallback)
    provider = create_ai_provider(settings)
    with pytest.raises(type(error)):
        asyncio.run(provider.diagnose(request))
    assert primary.calls == 1 and fallback.calls == 0 and provider.name == "gemini"


def test_total_operation_timeout_does_not_start_openai_fallback() -> None:
    request = _request()

    class BlockingProvider(_ScriptedProvider):
        async def diagnose(self, diagnosis_request: DiagnosisRequest) -> DiagnosisContent:
            self.calls += 1
            await asyncio.Event().wait()
            raise AssertionError("El timeout total debe cancelar la fase primaria.")

    primary = BlockingProvider("gemini", "primary-model")
    fallback = _ScriptedProvider(
        "openai", "fallback-model", content=asyncio.run(FakeAIProvider().diagnose(request))
    )
    provider = _FailoverProvider(primary=primary, fallback_factory=lambda: fallback)
    with pytest.raises(AITimeoutError):
        asyncio.run(_invoke(provider, request, timeout=0.01))
    assert primary.calls == 1 and fallback.calls == 0 and provider.name == "gemini"
