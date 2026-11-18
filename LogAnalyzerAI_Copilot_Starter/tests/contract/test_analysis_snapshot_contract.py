"""C4: frontera de persistencia sin eventos crudos (RB-029..044, ADR-013)."""

import hashlib
from datetime import UTC, datetime, timedelta, timezone
from typing import Any
from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError

from app.domain.events import DetectedFormat, LogFormat, Severity, TemporalQuality
from app.domain.groups import FingerprintKey, GroupFingerprint
from app.domain.snapshots import AnalysisSnapshot


def snapshot_data() -> dict[str, Any]:
    analysis_id, group_id = uuid4(), uuid4()
    instant = datetime(2026, 11, 6, 9, tzinfo=UTC)
    return {
        "metadata": {
            "id": analysis_id,
            "application_name": "demo",
            "original_filename": "spring.log",
            "original_sha256": "a" * 64,
            "file_size_bytes": 100,
            "requested_format": LogFormat.AUTO,
            "detected_format": DetectedFormat.SPRING_BOOT,
            "processing_status": "COMPLETED",
            "parser_version": "1.0.0",
            "created_at": instant,
            "completed_at": instant,
        },
        "statistics": {
            "total_lines": 3,
            "total_events": 2,
            "unparsed_lines": 0,
            "issue_events": 1,
            "unique_issue_groups": 1,
            "severity_counts": {
                "TRACE": 0,
                "DEBUG": 0,
                "INFO": 1,
                "WARN": 0,
                "ERROR": 1,
                "CRITICAL": 0,
                "UNKNOWN": 0,
            },
            "temporal_quality": TemporalQuality.ZONED,
            "first_event_at": instant,
            "last_event_at": instant,
        },
        "groups": (
            {
                "id": group_id,
                "analysis_id": analysis_id,
                "fingerprint": GroupFingerprint.from_key(
                    FingerprintKey(
                        detected_format=DetectedFormat.SPRING_BOOT,
                        severity=Severity.ERROR,
                        normalized_message="Query timed out",
                        exception_type="java.sql.SQLTimeoutException",
                    )
                ),
                "severity": Severity.ERROR,
                "normalized_message": "Query timed out",
                "exception_type": "java.sql.SQLTimeoutException",
                "occurrences": 1,
                "first_seen": instant,
                "last_seen": instant,
                "created_at": instant,
                "samples": (
                    {
                        "id": uuid4(),
                        "issue_group_id": group_id,
                        "sample_order": 1,
                        "line_start": 1,
                        "line_end": 2,
                        "sanitized_excerpt": "Query timed out",
                        "occurred_at": instant,
                    },
                ),
            },
        ),
    }


def test_snapshot_contains_only_persistible_aggregates() -> None:
    snapshot = AnalysisSnapshot.model_validate(snapshot_data())

    assert snapshot.context is None
    assert snapshot.warnings == ()
    assert snapshot.statistics.stats_schema_version == 1
    assert snapshot.groups[0].exception_type == "java.sql.SQLTimeoutException"
    assert set(snapshot.model_dump()) == {"metadata", "statistics", "groups", "context", "warnings"}
    serialized = snapshot.model_dump_json()
    assert "raw_message" not in serialized
    assert "raw_stack_trace" not in serialized
    assert "NormalizedLogEvent" not in serialized


def test_snapshot_and_nested_values_are_immutable() -> None:
    snapshot = AnalysisSnapshot.model_validate(snapshot_data())

    with pytest.raises(ValidationError):
        snapshot.groups[0].occurrences = 5  # type: ignore[misc]
    with pytest.raises(ValidationError):
        snapshot.statistics.severity_counts.ERROR = 5  # type: ignore[misc]
    with pytest.raises(ValidationError):
        snapshot.groups = ()  # type: ignore[misc]


@pytest.mark.parametrize("field", ["events", "raw_log", "raw_message", "diagnosis"])
def test_raw_or_unrelated_fields_cannot_cross_the_boundary(field: str) -> None:
    data = snapshot_data()
    data[field] = "untrusted"
    with pytest.raises(ValidationError):
        AnalysisSnapshot.model_validate(data)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("total_events", 3),
        ("total_events", 0),
        ("total_events", True),
        ("total_lines", 1),
        ("unparsed_lines", 4),
        ("unparsed_lines", -1),
        ("issue_events", 2),
        ("unique_issue_groups", 2),
        ("stats_schema_version", 2),
    ],
)
def test_inconsistent_statistics_are_rejected(field: str, value: object) -> None:
    data = snapshot_data()
    statistics = dict(data["statistics"])
    statistics[field] = value
    data["statistics"] = statistics
    with pytest.raises(ValidationError):
        AnalysisSnapshot.model_validate(data)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("analysis_id", uuid4()),
        ("severity", Severity.INFO),
        ("occurrences", 2),
        ("normalized_message", "x" * 1001),
        ("exception_type", "x" * 201),
        ("logger", "x" * 256),
        ("http_path", "/" + "x" * 500),
        ("http_path", "/orders?token=synthetic"),
        ("http_status", 600),
        ("normalized_message", "bad\x00text"),
        ("normalized_message", "\ud800"),
        ("last_seen", None),
    ],
)
def test_invalid_groups_are_rejected(field: str, value: object) -> None:
    data = snapshot_data()
    groups = list(data["groups"])
    groups[0] = {**groups[0], field: value}
    data["groups"] = tuple(groups)
    with pytest.raises(ValidationError):
        AnalysisSnapshot.model_validate(data)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("issue_group_id", uuid4()),
        ("sample_order", 4),
        ("line_start", 0),
        ("line_end", 4),
        ("sanitized_excerpt", "x" * 1201),
    ],
)
def test_invalid_sample_references_and_limits_are_rejected(field: str, value: object) -> None:
    data = snapshot_data()
    groups = list(data["groups"])
    group = dict(groups[0])
    sample = {**group["samples"][0], field: value}
    group["samples"] = (sample,)
    data["groups"] = (group,)
    with pytest.raises(ValidationError):
        AnalysisSnapshot.model_validate(data)


def test_information_only_analysis_needs_no_groups() -> None:
    data = snapshot_data()
    statistics = dict(data["statistics"])
    statistics.update(
        issue_events=0,
        unique_issue_groups=0,
        severity_counts={
            "TRACE": 0,
            "DEBUG": 0,
            "INFO": 2,
            "WARN": 0,
            "ERROR": 0,
            "CRITICAL": 0,
            "UNKNOWN": 0,
        },
    )
    data.update(statistics=statistics, groups=())

    assert AnalysisSnapshot.model_validate(data).groups == ()


@pytest.mark.parametrize("quality", list(TemporalQuality))
def test_all_temporal_modes_preserve_their_meaning(quality: TemporalQuality) -> None:
    data = snapshot_data()
    instant = datetime(2026, 11, 6, 9)
    if quality == TemporalQuality.ZONED:
        instant = instant.replace(tzinfo=UTC)
    comparable = quality in {TemporalQuality.ZONED, TemporalQuality.UNZONED}
    first = instant if comparable else None
    data["statistics"].update(temporal_quality=quality, first_event_at=first, last_event_at=first)
    data["groups"][0].update(first_seen=first, last_seen=first)
    data["groups"][0]["samples"][0]["occurred_at"] = first
    if comparable:
        data["statistics"]["timeline"] = {
            "bucket_minutes": 15,
            "timezone_mode": "UTC" if instant.tzinfo else "LOCAL",
            "points": ({"start": instant, "events": 2, "issues": 1},),
        }

    snapshot = AnalysisSnapshot.model_validate(data)

    assert snapshot.statistics.first_event_at == first
    if first is not None:
        assert snapshot.statistics.first_event_at is not None
        assert snapshot.statistics.first_event_at.tzinfo is first.tzinfo
    else:
        assert snapshot.statistics.timeline is None


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("original_filename", "../spring.log"),
        ("original_filename", "C:\\spring.log"),
        ("original_filename", "x" * 256),
        ("file_size_bytes", 2_097_153),
        ("original_sha256", "not-a-hash"),
        ("application_name", "x" * 121),
        ("id", UUID("00000000-0000-1000-8000-000000000001")),
        ("created_at", datetime(2026, 11, 6, 9)),
        ("completed_at", datetime(2026, 11, 6, 8, tzinfo=UTC)),
        ("requested_format", LogFormat.JSON_LINES),
    ],
)
def test_invalid_metadata_is_rejected(field: str, value: object) -> None:
    data = snapshot_data()
    data["metadata"][field] = value
    with pytest.raises(ValidationError):
        AnalysisSnapshot.model_validate(data)


def test_explicit_format_and_exact_size_limits_are_accepted() -> None:
    data = snapshot_data()
    data["metadata"].update(requested_format=LogFormat.SPRING_BOOT, file_size_bytes=2_097_152)
    snapshot = AnalysisSnapshot.model_validate(data)

    assert snapshot.metadata.file_size_bytes == 2_097_152


@pytest.mark.parametrize("failure", ["missing_level", "extra_level", "negative_count"])
def test_severity_map_is_complete_and_closed(failure: str) -> None:
    data = snapshot_data()
    counts = data["statistics"]["severity_counts"]
    if failure == "missing_level":
        del counts["UNKNOWN"]
    elif failure == "extra_level":
        counts["FATAL"] = 0
    else:
        counts["DEBUG"] = -1
    with pytest.raises(ValidationError):
        AnalysisSnapshot.model_validate(data)


@pytest.mark.parametrize("count", [0, 1, 2, 3])
def test_up_to_three_samples_are_supported(count: int) -> None:
    data = snapshot_data()
    data["statistics"].update(total_lines=6, total_events=3, issue_events=3)
    data["statistics"]["severity_counts"].update(INFO=0, ERROR=3)
    group = data["groups"][0]
    group["occurrences"] = 3
    sample = group["samples"][0]
    group["samples"] = tuple(
        {
            **sample,
            "id": uuid4(),
            "sample_order": order,
            "line_start": 2 * order - 1,
            "line_end": 2 * order,
        }
        for order in range(1, count + 1)
    )

    assert len(AnalysisSnapshot.model_validate(data).groups[0].samples) == count


@pytest.mark.parametrize("failure", ["four_samples", "duplicate_order", "duplicate_id", "inverted"])
def test_invalid_sample_collections_are_rejected(failure: str) -> None:
    data = snapshot_data()
    group = data["groups"][0]
    sample = group["samples"][0]
    group["occurrences"] = 4
    data["statistics"].update(total_lines=8, total_events=4, issue_events=4)
    data["statistics"]["severity_counts"].update(INFO=0, ERROR=4)
    other = {**sample, "id": uuid4(), "sample_order": 2}
    if failure == "four_samples":
        group["samples"] = tuple({**sample, "id": uuid4(), "sample_order": i} for i in range(1, 5))
    elif failure == "duplicate_order":
        group["samples"] = (sample, {**other, "sample_order": 1})
    elif failure == "duplicate_id":
        group["samples"] = (sample, {**other, "id": sample["id"]})
    else:
        group["samples"] = ({**sample, "line_start": 2, "line_end": 1},)
    with pytest.raises(ValidationError):
        AnalysisSnapshot.model_validate(data)


@pytest.mark.parametrize("field", ["id", "fingerprint"])
def test_group_identity_and_fingerprint_are_unique_per_analysis(field: str) -> None:
    data = snapshot_data()
    original = data["groups"][0]
    other = {
        **original,
        "id": uuid4(),
        "samples": (),
        "fingerprint": GroupFingerprint(value="b" * 64),
    }
    other[field] = original[field]
    data["groups"] = (original, other)
    data["statistics"].update(issue_events=2, unique_issue_groups=2)
    data["statistics"]["severity_counts"].update(INFO=0, ERROR=2)
    with pytest.raises(ValidationError):
        AnalysisSnapshot.model_validate(data)


def test_nested_instances_are_revalidated_even_if_copied_without_validation() -> None:
    data = snapshot_data()
    snapshot = AnalysisSnapshot.model_validate(data)
    invalid = snapshot.groups[0].model_copy(update={"occurrences": 0})
    data["groups"] = (invalid,)
    with pytest.raises(ValidationError):
        AnalysisSnapshot.model_validate(data)


@pytest.mark.parametrize(
    "failure", ["wrong_mode", "mixed", "unordered", "too_many", "naive", "offset"]
)
def test_invalid_timelines_are_rejected(failure: str) -> None:
    data = snapshot_data()
    instant = data["statistics"]["first_event_at"]
    timeline: dict[str, Any] = {
        "bucket_minutes": 15,
        "timezone_mode": "UTC",
        "points": ({"start": instant, "events": 2, "issues": 1},),
    }
    data["statistics"]["timeline"] = timeline
    if failure == "wrong_mode":
        timeline["timezone_mode"] = "LOCAL"
    elif failure == "mixed":
        data["statistics"].update(
            temporal_quality=TemporalQuality.MIXED, first_event_at=None, last_event_at=None
        )
    elif failure == "unordered":
        timeline["points"] = (timeline["points"][0], timeline["points"][0])
    elif failure == "too_many":
        timeline["points"][0]["events"] = 3
    elif failure == "naive":
        timeline["points"][0]["start"] = instant.replace(tzinfo=None)
    else:
        timeline["points"][0]["start"] = instant.astimezone(timezone(timedelta(hours=1)))
    with pytest.raises(ValidationError):
        AnalysisSnapshot.model_validate(data)


@pytest.mark.parametrize("failure", [None, "total", "route", "query", "status", "duplicate"])
def test_http_summary_contract(failure: str | None) -> None:
    data = snapshot_data()
    route = {"method": "GET", "path": "/orders", "status": 500, "count": 1}
    summary = {
        "total_requests": 2,
        "status_classes": {
            "1xx": 0,
            "2xx": 1,
            "3xx": 0,
            "4xx": 0,
            "5xx": 1,
        },
        "top_error_routes": (route,),
    }
    data["statistics"]["http_summary"] = summary
    if failure == "total":
        summary["total_requests"] = 3
    elif failure == "route":
        route["count"] = 2
    elif failure == "query":
        route["path"] = "/orders?secret=synthetic"
    elif failure == "status":
        route["status"] = 200
    elif failure == "duplicate":
        summary["top_error_routes"] = (route, route)
    if failure:
        with pytest.raises(ValidationError):
            AnalysisSnapshot.model_validate(data)
    else:
        snapshot = AnalysisSnapshot.model_validate(data)
        assert snapshot.statistics.http_summary is not None
        assert snapshot.statistics.http_summary.total_requests == 2
        encoded = snapshot.model_dump_json(by_alias=True)
        assert '"5xx":1' in encoded
        assert AnalysisSnapshot.model_validate_json(encoded) == snapshot


@pytest.mark.parametrize("failure", [None, "analysis", "hash", "size", "filename", "empty"])
def test_optional_context_is_sanitized_and_does_not_change_facts(failure: str | None) -> None:
    data = snapshot_data()
    baseline = AnalysisSnapshot.model_validate(data)
    markdown = "# Demo\nContenido de prueba depurado."
    context = {
        "analysis_id": data["metadata"]["id"],
        "original_filename": "context.md",
        "sanitized_markdown": markdown,
        "sanitized_sha256": hashlib.sha256(markdown.encode()).hexdigest(),
        "original_size_bytes": 20_480,
        "sanitizer_version": "1.0",
        "created_at": data["metadata"]["created_at"],
    }
    data["context"] = context
    if failure == "analysis":
        context["analysis_id"] = uuid4()
    elif failure == "hash":
        context["sanitized_sha256"] = "f" * 64
    elif failure == "size":
        context["original_size_bytes"] = 20_481
    elif failure == "filename":
        context["original_filename"] = "context.txt"
    elif failure == "empty":
        context["sanitized_markdown"] = "   "
    if failure:
        with pytest.raises(ValidationError):
            AnalysisSnapshot.model_validate(data)
    else:
        with_context = AnalysisSnapshot.model_validate(data)
        assert with_context.context is not None
        assert with_context.statistics == baseline.statistics
        assert with_context.groups == baseline.groups


@pytest.mark.parametrize("code", ["UNPARSED_LINES", "REDACTION_APPLIED"])
@pytest.mark.parametrize("status", ["COMPLETED", "COMPLETED_WITH_WARNINGS"])
def test_warning_status_distinguishes_quality_and_routine_redaction(code: str, status: str) -> None:
    data = snapshot_data()
    data["metadata"]["processing_status"] = status
    data["warnings"] = (
        {
            "id": uuid4(),
            "analysis_id": data["metadata"]["id"],
            "code": code,
            "message": "Aviso divulgable",
            "affected_lines": 1,
            "created_at": data["metadata"]["created_at"],
        },
    )
    if code == "UNPARSED_LINES" and status == "COMPLETED":
        with pytest.raises(ValidationError):
            AnalysisSnapshot.model_validate(data)
    else:
        assert len(AnalysisSnapshot.model_validate(data).warnings) == 1


@pytest.mark.parametrize("failure", ["analysis", "duplicate", "affected_lines", "code"])
def test_invalid_warnings_are_rejected(failure: str) -> None:
    data = snapshot_data()
    data["metadata"]["processing_status"] = "COMPLETED_WITH_WARNINGS"
    warning = {
        "id": uuid4(),
        "analysis_id": data["metadata"]["id"],
        "code": "TRUNCATED_SAMPLE",
        "message": "Muestra truncada",
        "affected_lines": 1,
        "created_at": data["metadata"]["created_at"],
    }
    data["warnings"] = (warning,)
    if failure == "analysis":
        warning["analysis_id"] = uuid4()
    elif failure == "duplicate":
        data["warnings"] = (warning, warning)
    elif failure == "affected_lines":
        warning["affected_lines"] = 4
    else:
        warning["code"] = "UNDEFINED_WARNING"
    with pytest.raises(ValidationError):
        AnalysisSnapshot.model_validate(data)
