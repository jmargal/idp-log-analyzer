"""Adaptador Gemini REST asincrono, sin herramientas ni efectos al importar."""

import asyncio
import math
import re
from dataclasses import dataclass, field
from typing import Annotated, ClassVar, Literal

import httpx
from pydantic import BaseModel, ConfigDict, Field, SecretStr

from app.ai.contracts import (
    AIInvalidResponseError,
    AINotConfiguredError,
    AITimeoutError,
    AIUnavailableError,
    DiagnosisContent,
    DiagnosisRequest,
    FollowUpAnswer,
    FollowUpRequest,
    parse_diagnosis,
)
from app.ai.followup import (
    MAX_FOLLOW_UP_PROMPT_BYTES,
    build_follow_up_prompt,
    parse_follow_up_answer,
)
from app.ai.http import read_json_response
from app.ai.prompts import build_prompt
from app.ai.telemetry import log_provider_call

GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"
MAX_PROMPT_BYTES = 262_144
MAX_OUTPUT_TOKENS = 8192


class _TextPart(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    text: str
    thought: Literal[False] = False
    thoughtSignature: str | None = None


class _Content(BaseModel):
    model_config = ConfigDict(strict=True, extra="ignore")
    role: Literal["model"] = "model"
    parts: Annotated[tuple[_TextPart, ...], Field(min_length=1)]


class _SafetyRating(BaseModel):
    model_config = ConfigDict(strict=True, extra="ignore")
    blocked: Literal[False] = False


class _Candidate(BaseModel):
    model_config = ConfigDict(strict=True, extra="ignore")
    finishReason: Literal["STOP"]
    content: _Content
    safetyRatings: tuple[_SafetyRating, ...] = ()
    groundingMetadata: None = None
    groundingAttributions: Annotated[tuple[object, ...], Field(max_length=0)] = ()
    citationMetadata: None = None


class _PromptFeedback(BaseModel):
    model_config = ConfigDict(strict=True, extra="ignore")
    blockReason: Literal["BLOCK_REASON_UNSPECIFIED"] | None = None
    safetyRatings: tuple[_SafetyRating, ...] = ()


class _Generation(BaseModel):
    model_config = ConfigDict(strict=True, extra="ignore")
    candidates: Annotated[tuple[_Candidate, ...], Field(min_length=1, max_length=1)]
    promptFeedback: _PromptFeedback | None = None
    error: None = None


def _parse_generation(raw: bytes, request: DiagnosisRequest) -> DiagnosisContent:
    try:
        raw.decode("utf-8")
        generation = _Generation.model_validate_json(raw)
    except ValueError:
        raise AIInvalidResponseError(stage="provider_envelope", upstream_status=200) from None
    text = "".join(part.text for part in generation.candidates[0].content.parts)
    try:
        return parse_diagnosis(text, request)
    except AIInvalidResponseError:
        raise AIInvalidResponseError(stage="c5_validation", upstream_status=200) from None


@dataclass(frozen=True, slots=True, kw_only=True)
class GeminiProvider:
    api_key: SecretStr = field(repr=False)
    model: str
    timeout_seconds: float = 250
    max_output_tokens: int = 2048
    transport: httpx.AsyncBaseTransport | None = field(default=None, repr=False, compare=False)
    name: ClassVar[str] = "gemini"

    def __post_init__(self) -> None:
        key = self.api_key.get_secret_value()
        if (
            not key
            or len(key) > 512
            or not key.isascii()
            or not key.isprintable()
            or any(character.isspace() for character in key)
            or re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,199}", self.model) is None
            or isinstance(self.timeout_seconds, bool)
            or not math.isfinite(self.timeout_seconds)
            or self.timeout_seconds <= 0
            or isinstance(self.max_output_tokens, bool)
            or not isinstance(self.max_output_tokens, int)
            or not 1 <= self.max_output_tokens <= MAX_OUTPUT_TOKENS
        ):
            raise AINotConfiguredError()

    @log_provider_call
    async def diagnose(self, request: DiagnosisRequest) -> DiagnosisContent:
        """Consume evidencia preparada y devuelve exclusivamente contenido C5 validado."""
        prompt = build_prompt(request)
        if len(prompt.system.encode("utf-8")) + len(prompt.user.encode("utf-8")) > MAX_PROMPT_BYTES:
            raise AIInvalidResponseError(stage="prompt_size")
        payload = {
            "systemInstruction": {"parts": [{"text": prompt.system}]},
            "contents": [{"role": "user", "parts": [{"text": prompt.user}]}],
            "generationConfig": {
                "responseMimeType": "application/json",
                "responseJsonSchema": DiagnosisContent.model_json_schema(),
                "candidateCount": 1,
                "maxOutputTokens": self.max_output_tokens,
            },
            "tools": [],
            "toolConfig": {"functionCallingConfig": {"mode": "NONE"}},
        }
        try:
            async with asyncio.timeout(self.timeout_seconds):
                async with (
                    httpx.AsyncClient(
                        transport=self.transport,
                        timeout=httpx.Timeout(self.timeout_seconds),
                        follow_redirects=False,
                        trust_env=False,
                    ) as client,
                    client.stream(
                        "POST",
                        f"{GEMINI_BASE_URL}/{self.model}:generateContent",
                        json=payload,
                        headers={
                            "x-goog-api-key": self.api_key.get_secret_value(),
                            "Accept": "application/json",
                            "Accept-Encoding": "identity",
                        },
                    ) as response,
                ):
                    raw = await read_json_response(response)
        except (TimeoutError, httpx.TimeoutException):
            raise AITimeoutError(stage="provider_timeout") from None
        except httpx.RequestError:
            raise AIUnavailableError(stage="transport") from None
        return _parse_generation(raw, request)

    @log_provider_call
    async def ask_follow_up(self, request: FollowUpRequest) -> FollowUpAnswer:
        prompt = build_follow_up_prompt(request)
        if (
            len(prompt.system.encode("utf-8")) + len(prompt.user.encode("utf-8"))
            > MAX_FOLLOW_UP_PROMPT_BYTES
        ):
            raise AIInvalidResponseError(stage="follow_up_prompt_size")
        payload = {
            "systemInstruction": {"parts": [{"text": prompt.system}]},
            "contents": [{"role": "user", "parts": [{"text": prompt.user}]}],
            "generationConfig": {
                "responseMimeType": "application/json",
                "responseJsonSchema": FollowUpAnswer.model_json_schema(),
                "candidateCount": 1,
                "maxOutputTokens": 2048,
            },
            "tools": [],
            "toolConfig": {"functionCallingConfig": {"mode": "NONE"}},
        }
        try:
            async with asyncio.timeout(self.timeout_seconds):
                async with (
                    httpx.AsyncClient(
                        transport=self.transport,
                        timeout=httpx.Timeout(self.timeout_seconds),
                        follow_redirects=False,
                        trust_env=False,
                    ) as client,
                    client.stream(
                        "POST",
                        f"{GEMINI_BASE_URL}/{self.model}:generateContent",
                        json=payload,
                        headers={
                            "x-goog-api-key": self.api_key.get_secret_value(),
                            "Accept": "application/json",
                            "Accept-Encoding": "identity",
                        },
                    ) as response,
                ):
                    raw = await read_json_response(response)
        except (TimeoutError, httpx.TimeoutException):
            raise AITimeoutError(stage="provider_timeout") from None
        except httpx.RequestError:
            raise AIUnavailableError(stage="transport") from None
        try:
            raw.decode("utf-8")
            generation = _Generation.model_validate_json(raw)
        except ValueError:
            raise AIInvalidResponseError(stage="provider_envelope", upstream_status=200) from None
        return parse_follow_up_answer(
            "".join(part.text for part in generation.candidates[0].content.parts)
        )
