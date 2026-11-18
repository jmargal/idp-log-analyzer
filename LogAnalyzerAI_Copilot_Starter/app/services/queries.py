"""Lecturas de detalle/informe desde persistencia; nunca reprocesan ni llaman a IA."""

import json
from uuid import UUID

from app.core.errors import AppError, ErrorCode
from app.domain.persistence import PersistenceDataError, PersistenceGateway, StoredDiagnosis
from app.domain.snapshots import AnalysisSnapshot
from app.schemas.analyses import (
    AnalysisDetailDTO,
    DiagnosisDTO,
    DiagnosisStatusDTO,
    FailedDiagnosisStatusDTO,
    ReportDTO,
    detail_dto,
    report_dto,
)


def _snapshot(analysis_id: UUID, gateway: PersistenceGateway) -> AnalysisSnapshot:
    snapshot = gateway.get(analysis_id)
    if snapshot is None:
        raise AppError(ErrorCode.ANALYSIS_NOT_FOUND)
    return snapshot


def _status(record: StoredDiagnosis | None) -> DiagnosisStatusDTO | FailedDiagnosisStatusDTO:
    if record is None:
        return DiagnosisStatusDTO()
    if record.status == "FAILED":
        try:
            code = ErrorCode(record.last_error_code or ErrorCode.INTERNAL_ERROR.value)
        except ValueError:
            code = ErrorCode.INTERNAL_ERROR
        return FailedDiagnosisStatusDTO(used_context=record.used_context, last_error_code=code)
    if record.status == "COMPLETED" and record.generated_at is None:
        raise PersistenceDataError("El diagnostico completado no tiene fecha.")
    return DiagnosisStatusDTO(
        status=record.status,
        used_context=record.used_context,
        generated_at=record.generated_at if record.status == "COMPLETED" else None,
    )


def get_detail(analysis_id: UUID, gateway: PersistenceGateway) -> AnalysisDetailDTO:
    snapshot = _snapshot(analysis_id, gateway)
    return detail_dto(snapshot, _status(gateway.get_diagnosis(analysis_id)))


def completed_diagnosis(record: StoredDiagnosis, snapshot: AnalysisSnapshot) -> DiagnosisDTO:
    """Proyectar una copia guardada sin consultar IA ni releer otro intento."""
    if record.status == "COMPLETED":
        if record.result is None:
            raise PersistenceDataError("El diagnostico completado no tiene resultado.")
        payload = {
            **record.result,
            "status": "COMPLETED",
            "used_context": record.used_context,
            "provider": record.provider,
            "model": record.model,
            "generated_at": None
            if record.generated_at is None
            else record.generated_at.isoformat(),
            "cached": True,
        }
        try:
            diagnosis = DiagnosisDTO.model_validate_json(json.dumps(payload))
        except ValueError:
            raise PersistenceDataError(
                "El diagnostico almacenado no satisface el contrato."
            ) from None
        available = {group.id for group in snapshot.groups}
        referenced = {
            group_id for item in diagnosis.hypotheses for group_id in item.evidence_group_ids
        }
        referenced.update(
            group_id for item in diagnosis.recommendations for group_id in item.related_group_ids
        )
        if not referenced <= available:
            raise PersistenceDataError("El diagnostico referencia grupos de otro analisis.")
        return diagnosis
    raise PersistenceDataError("El diagnostico almacenado no esta completado.")


def get_report(analysis_id: UUID, gateway: PersistenceGateway) -> ReportDTO:
    snapshot = _snapshot(analysis_id, gateway)
    record = gateway.get_diagnosis(analysis_id)
    state = _status(record)
    diagnosis = (
        completed_diagnosis(record, snapshot)
        if record is not None and record.status == "COMPLETED"
        else None
    )
    return report_dto(snapshot, state.status, diagnosis)
