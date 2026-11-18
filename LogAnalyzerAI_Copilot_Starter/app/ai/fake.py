"""T25: proveedor determinista offline para pruebas, sin simular una IA real."""

import json
from dataclasses import dataclass
from typing import ClassVar, Literal

from app.ai.contracts import (
    AINotConfiguredError,
    AITimeoutError,
    AIUnavailableError,
    DiagnosisContent,
    DiagnosisRequest,
    FollowUpAnswer,
    FollowUpRequest,
    parse_diagnosis,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class FakeAIProvider:
    failure: Literal["not_configured", "unavailable", "invalid_response", "timeout"] | None = None
    name: ClassVar[str] = "fake"
    model: ClassVar[str] = "offline-v1"

    def __post_init__(self) -> None:
        if self.failure not in {
            None,
            "not_configured",
            "unavailable",
            "invalid_response",
            "timeout",
        }:
            raise ValueError("El escenario del proveedor simulado no es valido.")

    async def diagnose(self, request: DiagnosisRequest) -> DiagnosisContent:
        if self.failure == "not_configured":
            raise AINotConfiguredError()
        if self.failure == "unavailable":
            raise AIUnavailableError()
        if self.failure == "invalid_response":
            return parse_diagnosis("respuesta simulada no valida", request)
        if self.failure == "timeout":
            raise AITimeoutError()
        hypotheses = []
        recommendations = []
        if request.groups:
            identifier = str(request.groups[0].id)
            hypotheses.append(
                {
                    "title": "Posible fallo pendiente de investigacion (simulado)",
                    "confidence": "LOW",
                    "reasoning": (
                        "El grupo citado registra incidencias; su causa no esta confirmada."
                    ),
                    "evidence_group_ids": [identifier],
                    "context_only": False,
                }
            )
            recommendations.append(
                {
                    "priority": 1,
                    "action": (
                        "Contrastar las muestras del grupo con metricas y trazas adicionales."
                    ),
                    "related_group_ids": [identifier],
                }
            )
        limitations = ["Resultado simulado offline; no se ha consultado ningun modelo de IA."]
        if request.context is not None:
            limitations.append("El contexto documental no demuestra la causa de las incidencias.")
        return parse_diagnosis(
            json.dumps(
                {
                    "assessment": "EVIDENCE_FOUND" if request.groups else "INSUFFICIENT_EVIDENCE",
                    "summary": "Diagnostico simulado: hay incidencias que requieren comprobacion."
                    if request.groups
                    else (
                        "Diagnostico simulado: no hay evidencia suficiente para proponer una causa."
                    ),
                    "hypotheses": hypotheses,
                    "recommendations": recommendations,
                    "limitations": limitations,
                }
            ),
            request,
        )

    async def ask_follow_up(self, request: FollowUpRequest) -> FollowUpAnswer:
        if self.failure == "not_configured":
            raise AINotConfiguredError()
        if self.failure == "unavailable":
            raise AIUnavailableError()
        if self.failure == "timeout":
            raise AITimeoutError()
        if self.failure == "invalid_response":
            from app.ai.followup import parse_follow_up_answer

            return parse_follow_up_answer("respuesta simulada no valida")
        return FollowUpAnswer(
            answer="Respuesta simulada: el informe debe interpretarse con cautela."
        )
