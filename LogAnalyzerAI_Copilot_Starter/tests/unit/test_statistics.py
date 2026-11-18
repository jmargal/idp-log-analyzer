"""RB-031..036: estadisticas reproducibles, tiempo comparable y calidad explicita."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path
from uuid import UUID

import pytest

from app.domain.events import (
    DetectedFormat,
    LogFormat,
    NormalizedLogEvent,
    Severity,
    TemporalQuality,
    severity_from_http_status,
)
from app.domain.snapshots import AnalysisSnapshot, AnalysisStatistics
from app.parsers.base import ParseResult, build_parse_result, split_lines
from app.parsers.detector import parse_log
from app.parsers.registry import DEFAULT_PARSERS
from app.services.grouping import group_issues
from app.services.statistics import build_quality_warnings, build_statistics

ANALYSIS_ID = UUID("11111111-1111-4111-8111-111111111111")
CREATED_AT = datetime(2026, 11, 9, 12, tzinfo=UTC)
FIRST_AT = datetime(2026, 11, 9, 9, 14, 59, tzinfo=UTC)
BASE_EVENT = NormalizedLogEvent(
    timestamp=FIRST_AT,
    level=Severity.ERROR,
    source_format=DetectedFormat.JSON_LINES,
    message="Consulta fallida pedidoId=101",
    line_start=1,
    line_end=1,
)


def _result(*events: NormalizedLogEvent, unparsed: int = 0, blank: int = 0) -> ParseResult:
    lines: list[str] = []
    positioned: list[NormalizedLogEvent] = []
    for event in events:
        span = event.line_end - event.line_start + 1
        positioned.append(replace(event, line_start=len(lines) + 1, line_end=len(lines) + span))
        lines.extend(["evento"] * span)
    lines.extend(["no interpretada"] * unparsed)
    lines.extend([""] * blank)
    return build_parse_result(DetectedFormat.JSON_LINES, lines, positioned)


def _statistics(result: ParseResult) -> AnalysisStatistics:
    groups = group_issues(result.events, analysis_id=ANALYSIS_ID, created_at=CREATED_AT)
    return build_statistics(result, groups)


def test_counts_keep_physical_lines_events_and_groups_separate() -> None:
    result = _result(
        replace(BASE_EVENT, line_end=3),
        replace(BASE_EVENT, message="Consulta fallida pedidoId=102"),
        replace(BASE_EVENT, level=Severity.INFO),
        unparsed=1,
        blank=2,
    )
    statistics = _statistics(result)
    assert statistics.total_lines == 8
    assert statistics.total_events == 3
    assert statistics.unparsed_lines == 1
    assert statistics.issue_events == 2
    assert statistics.unique_issue_groups == 1
    assert statistics.severity_counts.ERROR == 2
    assert statistics.severity_counts.INFO == 1
    assert sum(statistics.severity_counts.model_dump().values()) == 3
    assert statistics.stats_schema_version == 1


def test_timeline_respects_exact_quarter_hour_boundaries() -> None:
    second_at = datetime(2026, 11, 9, 9, 15, tzinfo=UTC)
    statistics = _statistics(_result(BASE_EVENT, replace(BASE_EVENT, timestamp=second_at)))
    assert statistics.temporal_quality == TemporalQuality.ZONED
    assert statistics.first_event_at == FIRST_AT
    assert statistics.last_event_at == second_at
    timeline = statistics.timeline
    assert timeline is not None
    assert timeline.bucket_minutes == 15
    assert timeline.timezone_mode == "UTC"
    assert [point.start.minute for point in timeline.points] == [0, 15]
    assert [point.events for point in timeline.points] == [1, 1]
    assert [point.issues for point in timeline.points] == [1, 1]


def test_local_times_are_not_assigned_utc() -> None:
    local = FIRST_AT.replace(tzinfo=None)
    statistics = _statistics(_result(replace(BASE_EVENT, timestamp=local)))
    assert statistics.temporal_quality == TemporalQuality.UNZONED
    assert statistics.first_event_at == local
    assert statistics.timeline is not None
    assert statistics.timeline.timezone_mode == "LOCAL"
    assert statistics.timeline.points[0].start.tzinfo is None


def test_mixed_time_kinds_disable_the_timeline() -> None:
    statistics = _statistics(
        _result(BASE_EVENT, replace(BASE_EVENT, timestamp=FIRST_AT.replace(tzinfo=None)))
    )
    assert statistics.temporal_quality == TemporalQuality.MIXED
    assert statistics.first_event_at is None
    assert statistics.last_event_at is None
    assert statistics.timeline is None


def test_absent_times_are_not_invented() -> None:
    statistics = _statistics(_result(replace(BASE_EVENT, timestamp=None)))
    assert statistics.temporal_quality == TemporalQuality.NONE
    assert statistics.first_event_at is None
    assert statistics.last_event_at is None
    assert statistics.timeline is None


def test_partial_timeline_counts_only_events_with_a_date() -> None:
    statistics = _statistics(_result(BASE_EVENT, replace(BASE_EVENT, timestamp=None)))
    assert statistics.total_events == 2
    assert statistics.temporal_quality == TemporalQuality.ZONED
    assert statistics.timeline is not None
    assert sum(point.events for point in statistics.timeline.points) == 1
    assert sum(point.issues for point in statistics.timeline.points) == 1


def test_http_summary_uses_real_states_and_routes() -> None:
    statistics = _statistics(
        _result(
            replace(BASE_EVENT, level=Severity.INFO, http_status=200),
            replace(BASE_EVENT, http_status=500, http_method="POST", http_path="/orders"),
            replace(BASE_EVENT, http_status=500, http_method="POST", http_path="/orders"),
            replace(
                BASE_EVENT,
                level=Severity.WARN,
                http_status=404,
                http_method="GET",
                http_path="/missing",
            ),
        )
    )
    summary = statistics.http_summary
    assert summary is not None
    assert summary.total_requests == 4
    assert summary.status_classes.model_dump(by_alias=True) == {
        "1xx": 0,
        "2xx": 1,
        "3xx": 0,
        "4xx": 1,
        "5xx": 2,
    }
    assert [
        (route.method, route.path, route.status, route.count) for route in summary.top_error_routes
    ] == [("POST", "/orders", 500, 2), ("GET", "/missing", 404, 1)]


def test_http_is_absent_without_statuses() -> None:
    assert _statistics(_result(BASE_EVENT)).http_summary is None


def test_groups_must_cover_the_recognized_issues() -> None:
    with pytest.raises(ValueError):
        build_statistics(_result(BASE_EVENT), ())


def test_no_events_cannot_form_completed_statistics() -> None:
    with pytest.raises(ValueError):
        build_statistics(_result(unparsed=1), ())


def test_quality_warnings_have_exact_physical_coverage() -> None:
    result = _result(
        replace(BASE_EVENT, timestamp=None, line_end=3),
        replace(BASE_EVENT, timestamp=FIRST_AT.replace(tzinfo=None)),
        unparsed=2,
    )
    warnings = build_quality_warnings(result, analysis_id=ANALYSIS_ID, created_at=CREATED_AT)
    assert {warning.code: warning.affected_lines for warning in warnings} == {
        "UNPARSED_LINES": 2,
        "PARTIAL_TIMESTAMP_COVERAGE": 3,
        "UNZONED_TIMESTAMPS": 1,
    }
    assert all(
        warning.analysis_id == ANALYSIS_ID and warning.created_at == CREATED_AT
        for warning in warnings
    )
    assert len({warning.id for warning in warnings}) == len(warnings)


def test_clean_zoned_input_has_no_quality_warning() -> None:
    assert (
        build_quality_warnings(_result(BASE_EVENT), analysis_id=ANALYSIS_ID, created_at=CREATED_AT)
        == ()
    )


def test_all_seven_levels_are_counted_without_inventing_issues() -> None:
    result = _result(*(replace(BASE_EVENT, level=level) for level in Severity))
    statistics = _statistics(result)
    assert statistics.severity_counts.model_dump() == {level.value: 1 for level in Severity}
    assert statistics.total_events == 7
    assert statistics.issue_events == 3
    assert statistics.unique_issue_groups == 3
    assert statistics.timeline is not None
    assert sum(point.events for point in statistics.timeline.points) == 7
    assert sum(point.issues for point in statistics.timeline.points) == 3


def test_information_only_has_zero_groups_and_zero_timeline_issues() -> None:
    statistics = _statistics(_result(replace(BASE_EVENT, level=Severity.INFO)))
    assert statistics.issue_events == statistics.unique_issue_groups == 0
    assert statistics.timeline is not None
    assert statistics.timeline.points[0].issues == 0


@pytest.mark.parametrize("zoned", [False, True])
def test_calendar_extremes_generate_only_occupied_buckets(zoned: bool) -> None:
    zone = UTC if zoned else None
    first = datetime(1, 1, 1, tzinfo=zone)
    last = datetime(9999, 12, 31, 23, 59, 59, tzinfo=zone)
    statistics = _statistics(
        _result(replace(BASE_EVENT, timestamp=last), replace(BASE_EVENT, timestamp=first))
    )
    assert statistics.first_event_at == first
    assert statistics.last_event_at == last
    assert statistics.timeline is not None
    assert len(statistics.timeline.points) == 2
    assert statistics.timeline.points[0].start == first
    assert statistics.timeline.points[1].start == last.replace(minute=45, second=0)


def test_aware_offsets_use_the_utc_bucket_from_c1() -> None:
    timestamp = datetime(2026, 11, 9, 12, 7, tzinfo=timezone(timedelta(hours=2)))
    statistics = _statistics(_result(replace(BASE_EVENT, timestamp=timestamp)))
    assert statistics.first_event_at == datetime(2026, 11, 9, 10, 7, tzinfo=UTC)
    assert statistics.timeline is not None
    assert statistics.timeline.points[0].start == datetime(2026, 11, 9, 10, tzinfo=UTC)


def test_buckets_are_chronological_not_input_order_and_keep_midnight() -> None:
    first = datetime(2026, 11, 8, 23, 59, 59, 999999, tzinfo=UTC)
    second = datetime(2026, 11, 9, tzinfo=UTC)
    statistics = _statistics(
        _result(replace(BASE_EVENT, timestamp=second), replace(BASE_EVENT, timestamp=first))
    )
    assert statistics.timeline is not None
    assert [point.start for point in statistics.timeline.points] == [
        first.replace(minute=45, second=0, microsecond=0),
        second,
    ]


@pytest.mark.parametrize("status", [100, 199, 200, 299, 300, 399, 400, 499, 500, 599])
def test_every_http_status_family_has_an_explicit_denominator(status: int) -> None:
    statistics = _statistics(
        _result(
            replace(
                BASE_EVENT,
                http_status=status,
                http_method="GET",
                http_path="/health",
                level=severity_from_http_status(status),
            ),
            replace(BASE_EVENT, level=Severity.INFO),
        )
    )
    summary = statistics.http_summary
    assert statistics.total_events == 2
    assert summary is not None
    assert summary.total_requests == 1
    assert summary.status_classes.model_dump(by_alias=True) == {
        f"{family}xx": int(family == status // 100) for family in range(1, 6)
    }
    assert len(summary.top_error_routes) == int(status >= 400)


def test_error_route_ranking_is_bounded_and_ties_are_stable() -> None:
    events = [
        replace(BASE_EVENT, http_status=500, http_method="GET", http_path=f"/route/{index:02}")
        for index in range(12)
    ]
    events.extend([events[-1]] * 3)
    first = _statistics(_result(*events)).http_summary
    reversed_order = _statistics(_result(*reversed(events))).http_summary
    assert first is not None and reversed_order is not None
    assert first.total_requests == 15
    assert first.status_classes.server_error == 15
    assert len(first.top_error_routes) == 10
    assert first.top_error_routes[0].path == "/route/11"
    assert first.top_error_routes[0].count == 4
    assert [route.path for route in first.top_error_routes[1:]] == [
        f"/route/{index:02}" for index in range(9)
    ]
    assert first == reversed_order


def test_routes_keep_method_status_and_uncertain_numeric_paths_separate() -> None:
    statistics = _statistics(
        _result(
            replace(BASE_EVENT, http_status=500, http_method="GET", http_path="/orders/123"),
            replace(BASE_EVENT, http_status=500, http_method="POST", http_path="/orders/123"),
            replace(BASE_EVENT, http_status=503, http_method="GET", http_path="/orders/123"),
            replace(BASE_EVENT, http_status=500, http_method="GET", http_path="/orders/456"),
        )
    )
    assert statistics.http_summary is not None
    assert len(statistics.http_summary.top_error_routes) == 4


@pytest.mark.parametrize(
    "event",
    [
        pytest.param(replace(BASE_EVENT, http_status=500), id="missing-method-and-path"),
        pytest.param(replace(BASE_EVENT, http_status=500, http_method="GET"), id="missing-path"),
        pytest.param(
            replace(BASE_EVENT, http_status=500, http_path="/orders"), id="missing-method"
        ),
        pytest.param(
            replace(BASE_EVENT, http_status=500, http_method="GET", http_path="/" + "x" * 500),
            id="path-over-limit",
        ),
        pytest.param(
            replace(BASE_EVENT, http_status=500, http_method="GET", http_path="/\x00"),
            id="nul-path",
        ),
        pytest.param(
            replace(BASE_EVENT, http_status=500, http_method="GET", http_path="/\ud800"),
            id="surrogate-path",
        ),
        pytest.param(
            replace(BASE_EVENT, http_status=500, http_method="G\x00ET", http_path="/orders"),
            id="nul-method",
        ),
        pytest.param(
            replace(BASE_EVENT, http_status=500, http_method="G\ud800ET", http_path="/orders"),
            id="surrogate-method",
        ),
    ],
)
def test_unrepresentable_error_route_keeps_http_counts_and_emits_warning(
    event: NormalizedLogEvent,
) -> None:
    result = _result(event)
    statistics = _statistics(result)
    assert statistics.http_summary is not None
    assert statistics.http_summary.total_requests == 1
    assert statistics.http_summary.status_classes.server_error == 1
    assert statistics.http_summary.top_error_routes == ()
    warnings = build_quality_warnings(result, analysis_id=ANALYSIS_ID, created_at=CREATED_AT)
    assert [(warning.code, warning.affected_lines) for warning in warnings] == [
        ("LIMITED_FORMAT_SUPPORT", 1)
    ]


def test_route_at_the_exact_c4_limit_is_preserved() -> None:
    path = "/" + "x" * 499
    statistics = _statistics(
        _result(replace(BASE_EVENT, http_status=500, http_method="GET", http_path=path))
    )
    assert statistics.http_summary is not None
    assert statistics.http_summary.top_error_routes[0].path == path


@pytest.mark.parametrize("change", ["occurrences", "severity"])
def test_group_counts_must_match_by_severity(change: str) -> None:
    result = _result(BASE_EVENT)
    group = group_issues(result.events, analysis_id=ANALYSIS_ID, created_at=CREATED_AT)[0]
    wrong = (
        group.model_copy(update={"occurrences": 2})
        if change == "occurrences"
        else group.model_copy(update={"severity": Severity.WARN})
    )
    with pytest.raises(ValueError):
        build_statistics(result, (wrong,))


@pytest.mark.parametrize("duplicate_id", [False, True])
def test_duplicate_groups_are_not_counted_as_unique(duplicate_id: bool) -> None:
    result = _result(BASE_EVENT, BASE_EVENT)
    group = group_issues(result.events, analysis_id=ANALYSIS_ID, created_at=CREATED_AT)[
        0
    ].model_copy(update={"occurrences": 1})
    second = (
        group
        if duplicate_id
        else group.model_copy(update={"id": UUID("22222222-2222-4222-8222-222222222222")})
    )
    with pytest.raises(ValueError):
        build_statistics(result, (group, second))


def test_groups_from_multiple_analyses_are_rejected() -> None:
    result = _result(BASE_EVENT, replace(BASE_EVENT, message="Otro fallo"))
    groups = group_issues(result.events, analysis_id=ANALYSIS_ID, created_at=CREATED_AT)
    second = groups[1].model_copy(
        update={"analysis_id": UUID("22222222-2222-4222-8222-222222222222")}
    )
    with pytest.raises(ValueError):
        build_statistics(result, (groups[0], second))


def test_missing_all_dates_has_an_explicit_coverage_warning() -> None:
    warnings = build_quality_warnings(
        _result(replace(BASE_EVENT, timestamp=None, line_end=3)),
        analysis_id=ANALYSIS_ID,
        created_at=CREATED_AT,
    )
    assert [(warning.code, warning.affected_lines) for warning in warnings] == [
        ("PARTIAL_TIMESTAMP_COVERAGE", 3)
    ]


def test_mixed_warning_counts_only_the_physical_ranges_with_dates() -> None:
    result = _result(
        replace(BASE_EVENT, line_end=2),
        replace(BASE_EVENT, timestamp=FIRST_AT.replace(tzinfo=None)),
        replace(BASE_EVENT, timestamp=None),
    )
    warnings = build_quality_warnings(result, analysis_id=ANALYSIS_ID, created_at=CREATED_AT)
    assert {warning.code: warning.affected_lines for warning in warnings} == {
        "PARTIAL_TIMESTAMP_COVERAGE": 1,
        "UNZONED_TIMESTAMPS": 1,
        "MIXED_TIMESTAMP_KINDS": 3,
    }


def test_quality_limits_do_not_double_count_the_same_event_or_echo_its_text() -> None:
    result = _result(
        replace(
            BASE_EVENT,
            level=Severity.UNKNOWN,
            http_status=500,
            message="SINTETICO_PRIVADO",
            line_end=2,
        )
    )
    warnings = build_quality_warnings(result, analysis_id=ANALYSIS_ID, created_at=CREATED_AT)
    assert len(warnings) == 1
    assert warnings[0].code == "LIMITED_FORMAT_SUPPORT"
    assert warnings[0].affected_lines == 2
    assert "SINTETICO_PRIVADO" not in warnings[0].message


def test_blank_lines_alone_do_not_create_quality_warnings() -> None:
    result = _result(BASE_EVENT, blank=3)
    assert _statistics(result).total_lines == 4
    assert build_quality_warnings(result, analysis_id=ANALYSIS_ID, created_at=CREATED_AT) == ()


def test_warning_operational_time_requires_utc() -> None:
    with pytest.raises(ValueError):
        build_quality_warnings(
            _result(BASE_EVENT, unparsed=1),
            analysis_id=ANALYSIS_ID,
            created_at=CREATED_AT.replace(tzinfo=None),
        )


@pytest.mark.parametrize(
    "filename",
    [
        "spring_boot.log",
        "python_logging.log",
        "nginx_access.log",
        "json_lines.jsonl",
        "json_lines_partial.jsonl",
    ],
)
def test_real_parser_groups_and_statistics_build_a_complete_c4_snapshot(filename: str) -> None:
    content = (Path(__file__).resolve().parents[2] / "examples" / filename).read_bytes()
    result = parse_log(split_lines(content.decode("utf-8-sig")), LogFormat.AUTO, DEFAULT_PARSERS)
    groups = group_issues(result.events, analysis_id=ANALYSIS_ID, created_at=CREATED_AT)
    statistics = build_statistics(result, groups)
    warnings = build_quality_warnings(result, analysis_id=ANALYSIS_ID, created_at=CREATED_AT)
    snapshot = AnalysisSnapshot.model_validate(
        {
            "metadata": {
                "id": ANALYSIS_ID,
                "original_filename": filename,
                "original_sha256": "0" * 64,
                "file_size_bytes": len(content),
                "requested_format": LogFormat.AUTO,
                "detected_format": result.source_format,
                "processing_status": "COMPLETED_WITH_WARNINGS" if warnings else "COMPLETED",
                "parser_version": "1.0.0",
                "created_at": CREATED_AT,
                "completed_at": CREATED_AT,
            },
            "statistics": statistics.model_dump(by_alias=True),
            "groups": groups,
            "context": None,
            "warnings": warnings,
        }
    )
    assert snapshot.statistics.total_events == len(result.events)
    assert snapshot.statistics.issue_events == sum(group.occurrences for group in groups)
    if statistics.timeline is not None:
        assert sum(point.events for point in statistics.timeline.points) == sum(
            event.timestamp is not None for event in result.events
        )
    if filename == "nginx_access.log":
        assert snapshot.statistics.http_summary is not None
        assert snapshot.statistics.http_summary.total_requests == 5
        assert '"1xx"' in snapshot.model_dump_json(by_alias=True)
    if filename == "json_lines_partial.jsonl":
        assert snapshot.statistics.unparsed_lines == 1
        assert any(warning.code == "UNPARSED_LINES" for warning in snapshot.warnings)
