"""Contrato C1: NormalizedLogEvent y tipos compartidos (anexo §4-5, RB-016..021, ADR-008/009)."""

import dataclasses
from datetime import UTC, datetime, timedelta, timezone

import pytest

from app.domain.events import (
    EMPTY_MESSAGE_PLACEHOLDER,
    DetectedFormat,
    LogFormat,
    NormalizedLogEvent,
    Severity,
    normalize_severity,
    severity_from_http_status,
)


def make_event(**overrides: object) -> NormalizedLogEvent:
    fields: dict[str, object] = {
        "timestamp": None,
        "level": Severity.INFO,
        "source_format": DetectedFormat.SPRING_BOOT,
        "message": "Started",
        "line_start": 1,
        "line_end": 1,
    }
    fields.update(overrides)
    return NormalizedLogEvent(**fields)  # type: ignore[arg-type]


def test_optional_fields_default_to_none() -> None:
    event = make_event()

    for name in ("service", "logger", "exception_type", "http_status", "http_method", "http_path"):
        assert getattr(event, name) is None


def test_event_is_immutable() -> None:
    event = make_event()

    with pytest.raises(dataclasses.FrozenInstanceError):
        event.message = "otro"  # type: ignore[misc]


# --- Timestamps (RB-019/020, ADR-008) ---


def test_zoned_timestamp_is_normalized_to_utc_keeping_the_instant() -> None:
    original = datetime(2026, 10, 28, 10, 15, 2, tzinfo=timezone(timedelta(hours=1)))

    event = make_event(timestamp=original)

    assert event.timestamp == original
    assert event.timestamp is not None and event.timestamp.utcoffset() == timedelta(0)
    assert event.timestamp.hour == 9
    assert event.has_zoned_timestamp


def test_unzoned_timestamp_keeps_local_time_without_assuming_utc() -> None:
    naive = datetime(2026, 10, 28, 10, 15, 2)

    event = make_event(timestamp=naive)

    assert event.timestamp == naive
    assert event.timestamp is not None and event.timestamp.tzinfo is None
    assert not event.has_zoned_timestamp


def test_missing_timestamp_is_allowed() -> None:
    event = make_event(timestamp=None)

    assert event.timestamp is None
    assert not event.has_zoned_timestamp


def test_utc_timestamp_is_unchanged() -> None:
    instant = datetime(2026, 10, 28, 9, 0, tzinfo=UTC)

    assert make_event(timestamp=instant).timestamp == instant


# --- Rango de líneas / multilínea (RB-012/013/021) ---


def test_multiline_event_spans_several_physical_lines() -> None:
    event = make_event(line_start=48, line_end=51, level=Severity.ERROR)

    assert (event.line_start, event.line_end) == (48, 51)


@pytest.mark.parametrize(("start", "end"), [(0, 1), (-1, 1), (5, 4)])
def test_invalid_line_range_is_rejected(start: int, end: int) -> None:
    with pytest.raises(ValueError, match="Rango de líneas"):
        make_event(line_start=start, line_end=end)


# --- Mensaje y HTTP ---


@pytest.mark.parametrize("message", ["", "   "])
def test_blank_message_is_rejected(message: str) -> None:
    with pytest.raises(ValueError, match="message"):
        make_event(message=message)


def test_placeholder_is_a_valid_message() -> None:
    assert make_event(message=EMPTY_MESSAGE_PLACEHOLDER).message == "<empty>"


@pytest.mark.parametrize("status", [99, 600])
def test_http_status_out_of_range_is_rejected(status: int) -> None:
    with pytest.raises(ValueError, match="http_status"):
        make_event(http_status=status)


@pytest.mark.parametrize("path", ["/orders?token=abc", "/orders#frag"])
def test_http_path_with_query_or_fragment_is_rejected(path: str) -> None:
    with pytest.raises(ValueError, match="http_path"):
        make_event(http_path=path)


def test_http_event_fields() -> None:
    event = make_event(
        source_format=DetectedFormat.NGINX_ACCESS,
        level=Severity.ERROR,
        message="POST /orders 500",
        http_method="POST",
        http_path="/orders",
        http_status=500,
    )

    assert (event.http_method, event.http_path, event.http_status) == ("POST", "/orders", 500)


# --- Enumeraciones y severidad (RB-017/018/024) ---


def test_detected_format_is_log_format_without_auto() -> None:
    assert {f.value for f in DetectedFormat} == {f.value for f in LogFormat} - {"AUTO"}


def test_severity_values_match_contract() -> None:
    assert [s.value for s in Severity] == [
        "TRACE",
        "DEBUG",
        "INFO",
        "WARN",
        "ERROR",
        "CRITICAL",
        "UNKNOWN",
    ]


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("WARNING", Severity.WARN),
        ("warn", Severity.WARN),
        ("FATAL", Severity.CRITICAL),
        ("Notice", Severity.INFO),
        (" error ", Severity.ERROR),
        ("CRITICAL", Severity.CRITICAL),
        ("TRACE", Severity.TRACE),
        ("VERBOSE", Severity.UNKNOWN),
        ("", Severity.UNKNOWN),
        (None, Severity.UNKNOWN),
    ],
)
def test_normalize_severity(raw: str | None, expected: Severity) -> None:
    assert normalize_severity(raw) is expected


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (100, Severity.INFO),
        (200, Severity.INFO),
        (301, Severity.INFO),
        (399, Severity.INFO),
        (400, Severity.WARN),
        (404, Severity.WARN),
        (499, Severity.WARN),
        (500, Severity.ERROR),
        (503, Severity.ERROR),
        (599, Severity.ERROR),
    ],
)
def test_severity_from_http_status(status: int, expected: Severity) -> None:
    assert severity_from_http_status(status) is expected


@pytest.mark.parametrize("status", [0, 99, 600])
def test_severity_from_invalid_http_status_raises(status: int) -> None:
    with pytest.raises(ValueError):
        severity_from_http_status(status)


@pytest.mark.parametrize("level", list(Severity))
def test_only_warn_error_critical_are_issues(level: Severity) -> None:
    expected = level in {Severity.WARN, Severity.ERROR, Severity.CRITICAL}

    assert make_event(level=level).is_issue is expected
