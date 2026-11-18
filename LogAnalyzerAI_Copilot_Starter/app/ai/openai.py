"""Adaptador OpenAI Chat Completions, restringido al contrato C5."""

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
from app.ai.gemini import MAX_OUTPUT_TOKENS, MAX_PROMPT_BYTES
from app.ai.http import read_json_response
from app.ai.prompts import build_prompt
from app.ai.telemetry import log_provider_call

OPENAI_CHAT_COMPLETIONS_URL = "https://api.openai.com/v1/chat/completions"


class _Message(BaseModel):
    model_config = ConfigDict(strict=True, extra="ignore")
    role: Literal["assistant"]
    content: str | None
    refusal: None = None
    tool_calls: Annotated[tuple[object, ...], Field(max_length=0)] = ()


class _Choice(BaseModel):
    model_config = ConfigDict(strict=True, extra="ignore")
    finish_reason: Literal["stop"]
    message: _Message


class _Completion(BaseModel):
    model_config = ConfigDict(strict=True, extra="ignore")
    choices: Annotated[tuple[_Choice, ...], Field(min_length=1, max_length=1)]
    error: None = None


def _parse_completion(raw: bytes, request: DiagnosisRequest) -> DiagnosisContent:
    try:
        raw.decode("utf-8")
        completion = _Completion.model_validate_json(raw)
    except ValueError:
        raise AIInvalidResponseError(stage="provider_envelope", upstream_status=200) from None
    content = completion.choices[0].message.content
    if content is None:
        raise AIInvalidResponseError(stage="missing_content", upstream_status=200)
    try:
        return parse_diagnosis(content, request)
    except AIInvalidResponseError:
        raise AIInvalidResponseError(stage="c5_validation", upstream_status=200) from None


@dataclass(frozen=True, slots=True, kw_only=True)
class OpenAIProvider:
    api_key: SecretStr = field(repr=False)
    model: str
    timeout_seconds: float = 250
    max_output_tokens: int = 2048
    transport: httpx.AsyncBaseTransport | None = field(default=None, repr=False, compare=False)
    name: ClassVar[str] = "openai"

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
        prompt = build_prompt(request)
        if len(prompt.system.encode("utf-8")) + len(prompt.user.encode("utf-8")) > MAX_PROMPT_BYTES:
            raise AIInvalidResponseError(stage="prompt_size")
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": prompt.system},
                {"role": "user", "content": prompt.user},
            ],
            "response_format": {
                "type": "json_schema",
                "json_schema": {
                    "name": "diagnosis",
                    "strict": True,
                    "schema": DiagnosisContent.model_json_schema(),
                },
            },
            "max_completion_tokens": self.max_output_tokens,
            "tools": [],
            "tool_choice": "none",
            "n": 1,
            "store": False,
            "stream": False,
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
                        OPENAI_CHAT_COMPLETIONS_URL,
                        json=payload,
                        headers={
                            "Authorization": f"Bearer {self.api_key.get_secret_value()}",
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
        return _parse_completion(raw, request)

    @log_provider_call
    async def ask_follow_up(self, request: FollowUpRequest) -> FollowUpAnswer:
        prompt = build_follow_up_prompt(request)
        if (
            len(prompt.system.encode("utf-8")) + len(prompt.user.encode("utf-8"))
            > MAX_FOLLOW_UP_PROMPT_BYTES
        ):
            raise AIInvalidResponseError(stage="follow_up_prompt_size")
        schema = FollowUpAnswer.model_json_schema()
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": prompt.system},
                {"role": "user", "content": prompt.user},
            ],
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": "follow_up_answer", "strict": True, "schema": schema},
            },
            "max_completion_tokens": 2048,
            "tools": [],
            "tool_choice": "none",
            "n": 1,
            "store": False,
            "stream": False,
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
                        OPENAI_CHAT_COMPLETIONS_URL,
                        json=payload,
                        headers={
                            "Authorization": f"Bearer {self.api_key.get_secret_value()}",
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
            completion = _Completion.model_validate_json(raw)
        except ValueError:
            raise AIInvalidResponseError(stage="provider_envelope", upstream_status=200) from None
        content = completion.choices[0].message.content
        if content is None:
            raise AIInvalidResponseError(stage="missing_content", upstream_status=200)
        return parse_follow_up_answer(content)
