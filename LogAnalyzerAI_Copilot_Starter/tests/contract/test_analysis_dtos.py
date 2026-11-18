"""Campos publicos de API-01/03/04/06 independientes de las columnas internas."""

import json

from app.domain.snapshots import AnalysisSnapshot
from app.schemas.analyses import DiagnosisStatusDTO, creation_dto, detail_dto, issue_dto, report_dto
from tests.contract.test_analysis_snapshot_contract import snapshot_data


def test_creation_context_and_statistics_have_exact_public_fields() -> None:
    snapshot = AnalysisSnapshot.model_validate(snapshot_data())
    output = json.loads(creation_dto(snapshot).model_dump_json(by_alias=True))
    assert set(output) == {
        "id",
        "application",
        "filename",
        "requested_format",
        "format",
        "status",
        "created_at",
        "completed_at",
        "statistics",
        "context",
        "warnings",
        "diagnosis_status",
    }
    assert output["context"] == {
        "provided": False,
        "filename": None,
        "size_bytes": None,
        "status": "NOT_PROVIDED",
    }
    assert "stats_schema_version" not in output["statistics"]
    assert output["diagnosis_status"] == "NOT_REQUESTED"
    assert output["statistics"]["timeline"] is None


def test_issue_samples_do_not_leak_internal_fields() -> None:
    snapshot = AnalysisSnapshot.model_validate(snapshot_data())
    output = issue_dto(snapshot.groups[0]).model_dump()
    assert isinstance(output["fingerprint"], str) and len(output["fingerprint"]) == 64
    assert "analysis_id" not in output and "created_at" not in output
    assert "fingerprint_version" not in output
    assert set(output["samples"][0]) == {"line_start", "line_end", "excerpt"}


def test_detail_and_report_keep_the_diagnosis_absence_explicit() -> None:
    snapshot = AnalysisSnapshot.model_validate(snapshot_data())
    detail = detail_dto(snapshot, DiagnosisStatusDTO()).model_dump()
    assert detail["file_sha256"] == snapshot.metadata.original_sha256
    assert "diagnosis_status" not in detail and "groups" not in detail
    assert detail["diagnosis"]["status"] == "NOT_REQUESTED"
    report = report_dto(snapshot, "NOT_REQUESTED", None).model_dump()
    assert report["diagnosis"] is None and report["diagnosis_status"] == "NOT_REQUESTED"
    assert report["issue_groups_total"] == 1 and not report["issues_truncated"]
    assert set(report["top_issues"][0]) == {
        "id",
        "severity",
        "normalized_message",
        "occurrences",
        "exception_type",
    }
