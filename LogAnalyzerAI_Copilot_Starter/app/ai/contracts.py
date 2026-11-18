"""C5: frontera de proveedor IA, salida estructurada y referencias verificables."""

from datetime import UTC, datetime
from typing import Annotated, Literal, Protocol, Self, runtime_checkable

from pydantic import UUID4, BaseModel, ConfigDict, Field, model_validator

from app.core.errors import ERROR_CATALOG, ErrorCode
from app.domain.snapshots import AnalysisStatistics, IssueGroup, SanitizedContext
from app.schemas.analyses import DiagnosisDTO, HypothesisDTO, RecommendationDTO, ReportDTO

MAX_RESPONSE_BYTES = 65_536


class AIProviderError(Exception):
    code = ErrorCode.AI_PROVIDER_UNAVAILABLE

    def __init__(self, *, stage: str = "provider", upstream_status: int | None = None) -> None:
        self.stage = stage
        self.upstream_status = upstream_status
        super().__init__(ERROR_CATALOG[self.code][1])


class AINotConfiguredError(AIProviderError):
    code = ErrorCode.AI_NOT_CONFIGURED


class AIUnavailableError(AIProviderError):
    code = ErrorCode.AI_PROVIDER_UNAVAILABLE

    def __init__(
        self,
        *,
        fallback_allowed: bool = True,
        stage: str = "transport",
        upstream_status: int | None = None,
    ) -> None:
        self.fallback_allowed = fallback_allowed
        super().__init__(stage=stage, upstream_status=upstream_status)


class AIInvalidResponseError(AIProviderError):
    code = ErrorCode.AI_INVALID_RESPONSE

    def __init__(self, *, stage: str = "c5_validation", upstream_status: int | None = None) -> None:
        super().__init__(stage=stage, upstream_status=upstream_status)


class AITimeoutError(AIProviderError):
    code = ErrorCode.AI_TIMEOUT

    def __init__(self, *, stage: str = "provider_timeout") -> None:
        super().__init__(stage=stage)


class _Contract(BaseModel):
    model_config = ConfigDict(
        strict=True, frozen=True, extra="forbid", revalidate_instances="always"
    )


class DiagnosisRequest(_Contract):
    analysis_id: UUID4
    statistics: AnalysisStatistics
    groups: tuple[IssueGroup, ...]
    context: SanitizedContext | None = None

    @model_validator(mode="after")
    def check_analysis_scope(self) -> Self:
        identifiers = {group.id for group in self.groups}
        if len(identifiers) != len(self.groups):
            raise ValueError("Las evidencias no pueden repetir grupos.")
        if any(group.analysis_id != self.analysis_id for group in self.groups):
            raise ValueError("Las evidencias deben pertenecer al mismo analisis.")
        if self.context is not None and self.context.analysis_id != self.analysis_id:
            raise ValueError("El contexto debe pertenecer al mismo analisis.")
        if len(self.groups) > self.statistics.unique_issue_groups:
            raise ValueError("La seleccion no puede superar los grupos calculados.")
        return self


class DiagnosisContent(_Contract):
    assessment: Literal["EVIDENCE_FOUND", "INSUFFICIENT_EVIDENCE"]
    summary: Annotated[str, Field(min_length=1, max_length=4000)]
    hypotheses: Annotated[tuple[HypothesisDTO, ...], Field(max_length=10)]
    recommendations: Annotated[tuple[RecommendationDTO, ...], Field(max_length=20)]
    limitations: Annotated[
        tuple[Annotated[str, Field(min_length=1, max_length=2000)], ...],
        Field(max_length=20),
    ]

    @model_validator(mode="after")
    def check_content_bounds(self) -> Self:
        if not self.summary.strip() or any(not item.strip() for item in self.limitations):
            raise ValueError("El resumen y las limitaciones no pueden estar vacios.")
        for hypothesis in self.hypotheses:
            if not hypothesis.title.strip() or len(hypothesis.title) > 200:
                raise ValueError("El titulo de hipotesis no cumple los limites.")
            if not hypothesis.reasoning.strip() or len(hypothesis.reasoning) > 4000:
                raise ValueError("El razonamiento no cumple los limites.")
        for recommendation in self.recommendations:
            if recommendation.priority < 1:
                raise ValueError("La prioridad debe ser un entero positivo.")
            if not recommendation.action.strip() or len(recommendation.action) > 2000:
                raise ValueError("La recomendacion no cumple los limites.")
        return self


class FollowUpTurn(_Contract):
    role: Literal["user", "assistant"]
    content: Annotated[str, Field(min_length=1, max_length=4000)]

    @model_validator(mode="after")
    def content_is_not_blank(self) -> Self:
        if not self.content.strip():
            raise ValueError("El mensaje no puede estar vacio.")
        return self


class FollowUpRequest(_Contract):
    question: Annotated[str, Field(min_length=1, max_length=1200)]
    report: ReportDTO
    history: Annotated[tuple[FollowUpTurn, ...], Field(max_length=8)] = ()

    @model_validator(mode="after")
    def check_request(self) -> Self:
        if not self.question.strip():
            raise ValueError("La pregunta no puede estar vacia.")
        if self.report.diagnosis_status != "COMPLETED" or self.report.diagnosis is None:
            raise ValueError("Se requiere un informe con diagnostico completado.")
        return self


class FollowUpAnswer(_Contract):
    answer: Annotated[str, Field(min_length=1, max_length=4000)]

    @model_validator(mode="after")
    def answer_is_not_blank(self) -> Self:
        if not self.answer.strip():
            raise ValueError("La respuesta no puede estar vacia.")
        return self


@runtime_checkable
class AIProvider(Protocol):
    @property
    def name(self) -> str: ...

    @property
    def model(self) -> str: ...

    async def diagnose(self, request: DiagnosisRequest) -> DiagnosisContent: ...


@runtime_checkable
class FollowUpProvider(Protocol):
    @property
    def name(self) -> str: ...

    @property
    def model(self) -> str: ...

    async def ask_follow_up(self, request: FollowUpRequest) -> FollowUpAnswer: ...


def _check_evidence(content: DiagnosisContent, request: DiagnosisRequest) -> None:
    available = {group.id for group in request.groups}
    corroborated = False
    for hypothesis in content.hypotheses:
        identifiers = hypothesis.evidence_group_ids
        if len(set(identifiers)) != len(identifiers) or not set(identifiers) <= available:
            raise AIInvalidResponseError()
        if hypothesis.context_only:
            if request.context is None or identifiers:
                raise AIInvalidResponseError()
        elif not identifiers:
            raise AIInvalidResponseError()
        else:
            corroborated = True
    for recommendation in content.recommendations:
        identifiers = recommendation.related_group_ids
        if len(set(identifiers)) != len(identifiers) or not set(identifiers) <= available:
            raise AIInvalidResponseError()
    if content.assessment == "EVIDENCE_FOUND" and not corroborated:
        raise AIInvalidResponseError()


def parse_diagnosis(raw_json: str | bytes, request: DiagnosisRequest) -> DiagnosisContent:
    try:
        encoded = raw_json.encode("utf-8") if isinstance(raw_json, str) else raw_json
        if len(encoded) > MAX_RESPONSE_BYTES:
            raise AIInvalidResponseError()
        encoded.decode("utf-8")
        content = DiagnosisContent.model_validate_json(encoded)
    except ValueError:
        raise AIInvalidResponseError() from None
    _check_evidence(content, request)
    return content


def build_diagnosis(
    content: DiagnosisContent,
    request: DiagnosisRequest,
    *,
    provider: str,
    model: str,
    generated_at: datetime,
) -> DiagnosisDTO:
    try:
        content = DiagnosisContent.model_validate(content)
    except ValueError:
        raise AIInvalidResponseError() from None
    _check_evidence(content, request)
    if not provider.strip() or not model.strip():
        raise ValueError("El proveedor y el modelo deben estar configurados.")
    if generated_at.tzinfo is None or generated_at.utcoffset() is None:
        raise ValueError("La fecha operativa debe incluir zona horaria.")
    return DiagnosisDTO(
        status="COMPLETED",
        assessment=content.assessment,
        summary=content.summary,
        used_context=request.context is not None,
        hypotheses=content.hypotheses,
        recommendations=content.recommendations,
        limitations=content.limitations,
        provider=provider,
        model=model,
        generated_at=generated_at.astimezone(UTC),
        cached=False,
    )
