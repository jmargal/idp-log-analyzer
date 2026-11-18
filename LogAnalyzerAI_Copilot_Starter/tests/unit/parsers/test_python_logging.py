"""Tests del parser PYTHON_LOGGING (T07): RB-012..RB-021 y gramática ADR-005/ADR-010."""

from datetime import datetime
from pathlib import Path

import pytest

from app.domain.events import (
    EMPTY_MESSAGE_PLACEHOLDER,
    DetectedFormat,
    NormalizedLogEvent,
    Severity,
)
from app.parsers.base import LogParser, ParseResult, split_lines
from app.parsers.python_logging import PythonLoggingParser
from tests.contract.conformance import (
    assert_conforms,
    assert_robust_against_adversarial_input,
)

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"
HEADER = "2026-10-28 10:15:02,123 - app.orders - ERROR - boom\n"


def _parse(text: str) -> ParseResult:
    parser: LogParser = PythonLoggingParser()
    return assert_conforms(parser, split_lines(text))


def _parse_fixture(name: str) -> ParseResult:
    return _parse((FIXTURES / name).read_text(encoding="utf-8"))


def _ranges(result: ParseResult) -> list[tuple[int, int]]:
    return [(event.line_start, event.line_end) for event in result.events]


def _only_event(text: str) -> NormalizedLogEvent:
    result = _parse(text)
    assert len(result.events) == 1
    return result.events[0]


def test_satisfies_log_parser_protocol() -> None:
    parser: LogParser = PythonLoggingParser()
    assert parser.source_format is DetectedFormat.PYTHON_LOGGING


def test_robust_against_adversarial_input() -> None:
    assert_robust_against_adversarial_input(PythonLoggingParser())


# --- Fixtures de TEST_DATA_MATRIX -------------------------------------------------------


def test_fixture_simple() -> None:
    result = _parse_fixture("python_simple.log")

    assert (result.total_lines, result.unparsed_lines, result.blank_lines) == (3, 0, 0)
    assert _ranges(result) == [(1, 1), (2, 2), (3, 3)]
    assert [event.level for event in result.events] == [
        Severity.INFO,
        Severity.WARN,
        Severity.ERROR,
    ]
    assert [event.logger for event in result.events] == [
        "app.orders.service",
        "app.payments",
        "app.orders.service",
    ]
    assert result.events[1].message == "Payment gateway slow: 2300 ms"
    assert result.events[2].timestamp == datetime(2026, 10, 28, 10, 15, 4, 789_000)
    assert all(not event.has_zoned_timestamp for event in result.events)
    assert all(event.service is None for event in result.events)
    assert all(event.exception_type is None for event in result.events)


def test_fixture_traceback_matches_matrix_oracle() -> None:
    result = _parse_fixture("python_traceback.log")

    assert (result.total_lines, result.unparsed_lines, result.blank_lines) == (11, 0, 0)
    assert result.events == (
        NormalizedLogEvent(
            timestamp=datetime(2026, 10, 28, 10, 20, 0, 1_000),
            level=Severity.INFO,
            source_format=DetectedFormat.PYTHON_LOGGING,
            message="Processing order 43",
            line_start=1,
            line_end=1,
            logger="app.orders.service",
        ),
        NormalizedLogEvent(
            timestamp=datetime(2026, 10, 28, 10, 20, 0, 250_000),
            level=Severity.ERROR,
            source_format=DetectedFormat.PYTHON_LOGGING,
            message="Failed to parse order payload",
            line_start=2,
            line_end=10,
            logger="app.orders.service",
            exception_type="ValueError",
        ),
        NormalizedLogEvent(
            timestamp=datetime(2026, 10, 28, 10, 20, 1),
            level=Severity.INFO,
            source_format=DetectedFormat.PYTHON_LOGGING,
            message="Order 43 moved to manual review",
            line_start=11,
            line_end=11,
            logger="app.orders.service",
        ),
    )
    assert all(event.timestamp is not None for event in result.events)
    assert all(not event.has_zoned_timestamp for event in result.events)
    assert [event.is_issue for event in result.events] == [False, True, False]


# --- Encabezado ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("level", "expected"),
    [
        ("DEBUG", Severity.DEBUG),
        ("INFO", Severity.INFO),
        ("WARNING", Severity.WARN),
        ("ERROR", Severity.ERROR),
        ("CRITICAL", Severity.CRITICAL),
        ("AUDIT", Severity.UNKNOWN),
    ],
)
def test_levels_are_normalized(level: str, expected: Severity) -> None:
    event = _only_event(f"2026-10-28 10:15:02,123 - app - {level} - msg")

    assert event.level is expected
    assert event.message == "msg"


def test_header_fields_and_naive_timestamp() -> None:
    event = _only_event("2026-10-28 23:59:59,999 - app.orders.service - INFO - ok")

    assert event.timestamp == datetime(2026, 10, 28, 23, 59, 59, 999_000)
    assert event.timestamp is not None
    assert event.timestamp.tzinfo is None
    assert event.logger == "app.orders.service"
    assert event.service is None
    assert (event.http_status, event.http_method, event.http_path) == (None, None, None)
    assert event.exception_type is None


@pytest.mark.parametrize(
    "line",
    [
        "2026-10-28 10:15:02,123 - app - ERROR - ",
        "2026-10-28 10:15:02,123 - app - ERROR -",
        "2026-10-28 10:15:02,123 - app - ERROR -    ",
    ],
)
def test_empty_message_uses_placeholder(line: str) -> None:
    assert _only_event(line).message == EMPTY_MESSAGE_PLACEHOLDER


def test_message_keeps_separators_and_is_right_stripped() -> None:
    event = _only_event("2026-10-28 10:15:02,123 - app - INFO - a - b: c   ")

    assert event.logger == "app"
    assert event.message == "a - b: c"


@pytest.mark.parametrize(
    "timestamp",
    [
        "2026-13-01 10:00:00,000",
        "2026-02-30 10:00:00,000",
        "2026-10-28 24:00:00,000",
        "2026-10-28 10:60:00,000",
    ],
)
def test_impossible_date_first_line_is_orphan(timestamp: str) -> None:
    result = _parse(
        f"{timestamp} - app - ERROR - imposible\n2026-10-28 10:00:00,000 - app - INFO - ok\n"
    )

    assert _ranges(result) == [(2, 2)]
    assert result.unparsed_lines == 1


def test_impossible_date_after_header_is_continuation() -> None:
    result = _parse(
        "2026-10-28 10:00:00,000 - app - INFO - ok\n"
        "2026-02-30 10:00:00,000 - app - ERROR - imposible\n"
    )

    assert _ranges(result) == [(1, 2)]
    assert result.events[0].level is Severity.INFO
    assert result.unparsed_lines == 0


def test_orphan_lines_before_first_header() -> None:
    result = _parse(
        "starting worker\n"
        '  File "x.py", line 1, in <module>\n'
        "2026-10-28 10:00:00,000 - app - INFO - ok\n"
    )

    assert (result.total_lines, result.unparsed_lines, result.blank_lines) == (3, 2, 0)
    assert _ranges(result) == [(3, 3)]


# --- Multilínea y exception_type ----------------------------------------------------------


def test_blank_lines_inside_and_after_event() -> None:
    result = _parse(
        HEADER + "Traceback (most recent call last):\n"
        '  File "/srv/app/x.py", line 1, in <module>\n'
        "\n"
        "ValueError: boom\n"
        "\n"
        "   \n"
    )

    assert (result.total_lines, result.unparsed_lines, result.blank_lines) == (7, 0, 2)
    assert _ranges(result) == [(1, 5)]
    assert result.events[0].exception_type == "ValueError"


def test_blank_line_between_headers_is_not_part_of_event() -> None:
    result = _parse(
        "2026-10-28 10:15:02,123 - app - INFO - a\n\n2026-10-28 10:15:03,123 - app - INFO - b\n"
    )

    assert _ranges(result) == [(1, 1), (3, 3)]
    assert result.blank_lines == 1


def test_exception_chain_reports_last_raised_exception() -> None:
    event = _only_event(
        "2026-10-28 10:15:02,123 - app.orders - ERROR - Order lookup failed\n"
        "Traceback (most recent call last):\n"
        '  File "/srv/app/orders/repo.py", line 10, in get\n'
        "    return CACHE[order_id]\n"
        "KeyError: 'order-42'\n"
        "\n"
        "During handling of the above exception, another exception occurred:\n"
        "\n"
        "Traceback (most recent call last):\n"
        '  File "/srv/app/orders/service.py", line 30, in load\n'
        '    raise RuntimeError("order not available")\n'
        "RuntimeError: order not available\n"
    )

    assert event.exception_type == "RuntimeError"
    assert (event.line_start, event.line_end) == (1, 12)


def test_qualified_exception_name() -> None:
    event = _only_event(
        HEADER + "Traceback (most recent call last):\n"
        '  File "/srv/app/client.py", line 5, in fetch\n'
        "    return session.get(url)\n"
        "requests.exceptions.ConnectionError: HTTPSConnectionPool(host='api.example.invalid')\n"
    )

    assert event.exception_type == "requests.exceptions.ConnectionError"


def test_exception_without_text() -> None:
    event = _only_event(
        HEADER + "Traceback (most recent call last):\n"
        '  File "/srv/app/worker.py", line 12, in run\n'
        "    time.sleep(5)\n"
        "KeyboardInterrupt\n"
    )

    assert event.exception_type == "KeyboardInterrupt"


def test_indented_traceback_marker_is_accepted() -> None:
    event = _only_event(HEADER + "  Traceback (most recent call last):\nOSError: disk full\n")

    assert event.exception_type == "OSError"


def test_multiline_message_without_traceback_has_no_exception_type() -> None:
    event = _only_event(
        "2026-10-28 10:15:02,123 - app.config - INFO - Config loaded\n"
        "  db.pool.size=10\n"
        "ValueError: looks like an exception but there is no traceback\n"
    )

    assert event.exception_type is None
    assert (event.line_start, event.line_end) == (1, 3)


def test_exception_line_before_traceback_is_ignored() -> None:
    event = _only_event(
        HEADER + "KeyError: early\nTraceback (most recent call last):\n"
        '  File "x.py", line 1, in <module>\n'
    )

    assert event.exception_type is None


def test_indented_or_free_text_lines_do_not_replace_exception() -> None:
    event = _only_event(
        HEADER + "Traceback (most recent call last):\n"
        '  File "x.py", line 1, in <module>\n'
        "ValueError: boom\n"
        "    NotAnException: indented\n"
        "retry scheduled in 5 s\n"
    )

    assert event.exception_type == "ValueError"
    assert event.line_end == 6


def test_continuation_text_is_not_copied_to_message() -> None:
    event = _only_event(
        "2026-10-28 10:15:02,123 - app - ERROR - header only\n"
        "Traceback (most recent call last):\n"
        "ValueError: secret detail\n"
    )

    assert event.message == "header only"


def test_adding_traceback_does_not_add_events() -> None:
    trace = (
        "Traceback (most recent call last):\n"
        '  File "/srv/app/x.py", line 1, in <module>\n'
        "    main()\n"
        "ValueError: boom\n"
    )

    plain = _parse(HEADER + HEADER)
    with_trace = _parse(HEADER + trace + HEADER + trace)

    assert len(with_trace.events) == len(plain.events) == 2
    assert with_trace.unparsed_lines == plain.unparsed_lines == 0
    assert [event.exception_type for event in with_trace.events] == ["ValueError"] * 2


# --- Falsos positivos ---------------------------------------------------------------------


@pytest.mark.parametrize(
    "line",
    [
        "2026-10-28T10:15:02.123Z ERROR 1234 --- [orders] [main] o.example.OrderService : "
        "Query failed",
        "2026-10-28 09:00:00.123  INFO 1 --- [main] c.e.App : Started",
        '192.0.2.10 - - [28/Oct/2026:10:15:02 +0100] "GET /orders HTTP/1.1" 200 320 "-" "Test/1.0"',
        '{"timestamp":"2026-10-28T10:15:02Z","level":"ERROR","message":"x"}',
        "2026-10-28 10:15:02 - app - ERROR - sin milisegundos",
        "2026-10-28T10:15:02,123 - app - ERROR - separador T",
        "2026-10-28 10:15:02,12 - app - ERROR - dos dígitos",
        "2026-10-28 10:15:02,1234 - app - ERROR - cuatro dígitos",
        "2026-10-28 10:15:02,123 -  - ERROR - logger vacío",
        "2026-10-28 10:15:02,123 - app - error - nivel en minúsculas",
        "2026-10-28 10:15:02,123 - app - ERROR",
        # Hallazgo QA T10: logger con solo espacios o con espacios alrededor.
        "2026-10-28 10:15:02,123 -   - ERROR - logger de espacios",
        "2026-10-28 10:15:02,123 -  app - INFO - espacio inicial",
    ],
)
def test_other_formats_produce_no_events(line: str) -> None:
    result = _parse(line)

    assert result.events == ()
    assert result.unparsed_lines == 1
