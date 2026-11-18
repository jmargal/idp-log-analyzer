"""Tests del parser SPRING_BOOT (T06): RB-012..RB-021 y gramática ADR-010."""

from datetime import UTC, datetime
from pathlib import Path

import pytest

from app.domain.events import (
    EMPTY_MESSAGE_PLACEHOLDER,
    DetectedFormat,
    NormalizedLogEvent,
    Severity,
)
from app.parsers.base import LogParser, ParseResult, split_lines
from app.parsers.spring_boot import SpringBootParser
from tests.contract.conformance import (
    assert_conforms,
    assert_robust_against_adversarial_input,
)

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


def _parse(text: str) -> ParseResult:
    parser: LogParser = SpringBootParser()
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
    parser: LogParser = SpringBootParser()
    assert parser.source_format is DetectedFormat.SPRING_BOOT


def test_robust_against_adversarial_input() -> None:
    assert_robust_against_adversarial_input(SpringBootParser())


# --- Fixtures de TEST_DATA_MATRIX -------------------------------------------------------


def test_fixture_simple() -> None:
    result = _parse_fixture("spring_simple.log")

    assert (result.total_lines, result.unparsed_lines, result.blank_lines) == (3, 0, 0)
    assert [event.level for event in result.events] == [
        Severity.INFO,
        Severity.WARN,
        Severity.ERROR,
    ]
    assert _ranges(result) == [(1, 1), (2, 2), (3, 3)]
    assert [event.logger for event in result.events] == [
        "o.example.OrderApplication",
        "o.example.OrderService",
        "o.example.PaymentService",
    ]
    assert result.events[0].message == "Started OrderApplication in 2.345 seconds"
    assert result.events[2].timestamp == datetime(2026, 10, 28, 10, 15, 2, 500_000, tzinfo=UTC)
    assert all(event.service == "orders" for event in result.events)
    assert all(event.exception_type is None for event in result.events)


def test_fixture_stacktrace_matches_matrix_oracle() -> None:
    result = _parse_fixture("spring_stacktrace.log")

    assert (result.total_lines, result.unparsed_lines, result.blank_lines) == (5, 0, 0)
    assert result.events == (
        NormalizedLogEvent(
            timestamp=datetime(2026, 10, 28, 10, 15, 2, 123_000, tzinfo=UTC),
            level=Severity.ERROR,
            source_format=DetectedFormat.SPRING_BOOT,
            message="Query failed",
            line_start=1,
            line_end=4,
            service="orders",
            logger="o.example.OrderService",
            exception_type="java.sql.SQLTimeoutException",
        ),
        NormalizedLogEvent(
            timestamp=datetime(2026, 10, 28, 10, 15, 3, 100_000, tzinfo=UTC),
            level=Severity.INFO,
            source_format=DetectedFormat.SPRING_BOOT,
            message="Retrying",
            line_start=5,
            line_end=5,
            service="orders",
            logger="o.example.OrderService",
        ),
    )
    assert all(event.timestamp is not None for event in result.events)
    assert all(event.has_zoned_timestamp for event in result.events)
    assert [event.is_issue for event in result.events] == [True, False]


def test_fixture_orphan() -> None:
    result = _parse_fixture("spring_orphan.log")

    assert (result.total_lines, result.unparsed_lines, result.blank_lines) == (4, 1, 1)
    assert _ranges(result) == [(3, 3), (4, 4)]
    assert [event.level for event in result.events] == [Severity.INFO, Severity.ERROR]
    assert all(event.service is None for event in result.events)


# --- Encabezado ---------------------------------------------------------------------------


def test_custom_java_header_preserves_message_and_local_timestamp() -> None:
    message = (
        "[demo,trace-demo,span-demo,false] - requestMethod=POST requestURI=/demo "
        '- [DemoClient#request] {"result":"ok"}'
    )
    event = _only_event(
        f"24 Nov 2025 08:28:07,155 [http-nio-8080-exec-4] DEBUG DemoClient:72 - {message}"
    )

    assert event == NormalizedLogEvent(
        timestamp=datetime(2025, 11, 24, 8, 28, 7, 155_000),
        level=Severity.DEBUG,
        source_format=DetectedFormat.SPRING_BOOT,
        message=message,
        line_start=1,
        line_end=1,
        logger="DemoClient",
    )


@pytest.mark.parametrize(
    ("month", "number"),
    [
        ("Jan", 1),
        ("Feb", 2),
        ("Mar", 3),
        ("Apr", 4),
        ("May", 5),
        ("Jun", 6),
        ("Jul", 7),
        ("Aug", 8),
        ("Sep", 9),
        ("Oct", 10),
        ("Nov", 11),
        ("Dec", 12),
    ],
)
def test_custom_java_month_names_and_single_digit_day(month: str, number: int) -> None:
    event = _only_event(f"4 {month} 2025 08:28:07,155 [main] INFO DemoClient:72 - ok")

    assert event.timestamp == datetime(2025, number, 4, 8, 28, 7, 155_000)


@pytest.mark.parametrize(
    ("level", "expected"),
    [
        ("TRACE", Severity.TRACE),
        ("DEBUG", Severity.DEBUG),
        ("INFO", Severity.INFO),
        ("WARN", Severity.WARN),
        ("ERROR", Severity.ERROR),
        ("FATAL", Severity.CRITICAL),
    ],
)
def test_custom_java_padded_levels_and_qualified_logger(level: str, expected: Severity) -> None:
    event = _only_event(
        f"24 Nov 2025 08:28:07,155 [worker-1] {level:>5} o.example.Demo$Inner:123 - a: b : c   "
    )

    assert event.level is expected
    assert event.logger == "o.example.Demo$Inner"
    assert event.message == "a: b : c"
    assert event.service is None


@pytest.mark.parametrize(
    "timestamp",
    [
        "31 Nov 2025 08:28:07,155",
        "29 Feb 2025 08:28:07,155",
        "00 Nov 2025 08:28:07,155",
        "24 Xxx 2025 08:28:07,155",
        "24 Nov 0000 08:28:07,155",
        "24 Nov 2025 24:28:07,155",
        "24 Nov 2025 08:60:07,155",
        "24 Nov 2025 08:28:60,155",
    ],
)
def test_custom_java_invalid_timestamp_is_unparsed(timestamp: str) -> None:
    result = _parse(f"{timestamp} [main] INFO DemoClient:72 - no valido")

    assert result.events == ()
    assert result.unparsed_lines == 1


def test_custom_java_leap_day_is_valid() -> None:
    event = _only_event("29 Feb 2024 08:28:07,155 [main] INFO DemoClient:72 - ok")

    assert event.timestamp == datetime(2024, 2, 29, 8, 28, 7, 155_000)


@pytest.mark.parametrize("ending", ["-", "- ", "-    "])
def test_custom_java_empty_message_uses_placeholder(ending: str) -> None:
    event = _only_event(f"24 Nov 2025 08:28:07,155 [main] INFO DemoClient:72 {ending}")

    assert event.message == EMPTY_MESSAGE_PLACEHOLDER


@pytest.mark.parametrize(
    "header",
    [
        "24 Nov 2025 08:28:07,155 main INFO DemoClient:72 - ok",
        "24 Nov 2025 08:28:07,155 [main] INFO DemoClient - ok",
        "24 Nov 2025 08:28:07,155 [main] INFO DemoClient:72 : ok",
    ],
)
def test_custom_java_requires_thread_source_line_and_separator(header: str) -> None:
    result = _parse(header)

    assert result.events == ()
    assert result.unparsed_lines == 1


def test_custom_java_multiline_and_standard_header_keep_separate_events() -> None:
    result = _parse(
        "linea huerfana\n"
        "24 Nov 2025 08:28:07,155 [main] ERROR o.example.Demo:72 - fallo\n"
        "java.lang.IllegalStateException: fallo sintetico\n"
        "    at o.example.Demo.run(Demo.java:72)\n"
        "24 Nov 2025 08:28:08,001 [main] WARN o.example.Demo:73 - reintento\n"
        "2025-11-24T08:28:09.000Z INFO 1 --- [main] o.example.Demo : listo\n"
    )

    assert (result.total_lines, result.unparsed_lines, result.blank_lines) == (6, 1, 0)
    assert _ranges(result) == [(2, 4), (5, 5), (6, 6)]
    assert [event.level for event in result.events] == [
        Severity.ERROR,
        Severity.WARN,
        Severity.INFO,
    ]
    assert [event.exception_type for event in result.events] == [
        "java.lang.IllegalStateException",
        None,
        None,
    ]
    assert result.events[0].timestamp == datetime(2025, 11, 24, 8, 28, 7, 155_000)
    assert result.events[2].timestamp == datetime(2025, 11, 24, 8, 28, 9, tzinfo=UTC)


@pytest.mark.parametrize("separator", [".", ","])
def test_boot2_without_offset_and_single_bracket_is_naive(separator: str) -> None:
    event = _only_event(
        f"2026-10-28 10:15:02{separator}123  INFO 4321 --- [           main] "
        "o.s.b.StartupInfoLogger                  : Starting App"
    )

    assert event.timestamp is not None
    assert event.timestamp.tzinfo is None
    assert event.timestamp == datetime(2026, 10, 28, 10, 15, 2, 123_000)
    assert event.service is None
    assert event.logger == "o.s.b.StartupInfoLogger"
    assert event.message == "Starting App"


def test_single_bracket_without_padding() -> None:
    event = _only_event("2026-10-28T10:15:02.123 INFO 1 --- [main] o.e.App : ok")

    assert event.service is None
    assert event.logger == "o.e.App"


def test_empty_app_bracket_gives_no_service() -> None:
    event = _only_event("2026-10-28T10:15:02.123Z INFO 1 --- [] [main] o.e.App : ok")

    assert event.service is None


@pytest.mark.parametrize("offset", ["+01:00", "+0100"])
def test_positive_offsets_are_converted_to_utc(offset: str) -> None:
    event = _only_event(f"2026-10-28T10:15:02.123{offset} INFO 1 --- [app] [main] o.e.App : ok")

    assert event.timestamp is not None
    assert event.timestamp.tzinfo is UTC
    assert event.timestamp == datetime(2026, 10, 28, 9, 15, 2, 123_000, tzinfo=UTC)


def test_negative_offset_is_converted_to_utc() -> None:
    event = _only_event("2026-10-28T22:30:00.000-0530 INFO 1 --- [main] o.e.App : ok")

    assert event.timestamp == datetime(2026, 10, 29, 4, 0, tzinfo=UTC)


def test_fatal_is_normalized_to_critical() -> None:
    event = _only_event("2026-10-28T10:15:02.123Z FATAL 1 --- [main] o.e.App : down")

    assert event.level is Severity.CRITICAL
    assert event.is_issue


@pytest.mark.parametrize(
    ("level", "expected"),
    [
        ("TRACE", Severity.TRACE),
        ("DEBUG", Severity.DEBUG),
        (" INFO", Severity.INFO),
        (" WARN", Severity.WARN),
        ("ERROR", Severity.ERROR),
    ],
)
def test_padded_levels(level: str, expected: Severity) -> None:
    event = _only_event(f"2026-10-28 10:15:02.123   {level}   99 --- [main] o.e.App : padded")

    assert event.level is expected
    assert event.message == "padded"


@pytest.mark.parametrize(
    "line",
    [
        "2026-10-28T10:15:02.123Z ERROR 1 --- [main] o.e.App : ",
        "2026-10-28T10:15:02.123Z ERROR 1 --- [main] o.e.App :",
        "2026-10-28T10:15:02.123Z ERROR 1 --- [main] o.e.App :    ",
    ],
)
def test_empty_message_uses_placeholder(line: str) -> None:
    assert _only_event(line).message == EMPTY_MESSAGE_PLACEHOLDER


def test_message_keeps_colons_and_is_right_stripped() -> None:
    event = _only_event("2026-10-28T10:15:02.123Z WARN 1 --- [main] o.e.App : a: b : c   ")

    assert event.message == "a: b : c"


@pytest.mark.parametrize(
    "timestamp",
    [
        "2026-13-01 10:00:00.000",
        "2026-02-30 10:00:00.000",
        "2026-10-28 24:00:00.000",
        "2026-10-28 10:60:00.000",
        "2026-10-28T10:00:00.000+24:00",
        "2026-10-28T10:00:00.000+0160",
    ],
)
def test_impossible_date_first_line_is_orphan(timestamp: str) -> None:
    result = _parse(
        f"{timestamp} ERROR 1 --- [main] o.e.App : imposible\n"
        "2026-10-28 10:00:00.000 INFO 1 --- [main] o.e.App : ok\n"
    )

    assert _ranges(result) == [(2, 2)]
    assert result.unparsed_lines == 1


def test_impossible_date_after_header_is_continuation() -> None:
    result = _parse(
        "2026-10-28 10:00:00.000 INFO 1 --- [main] o.e.App : ok\n"
        "2026-13-01 10:00:00.000 ERROR 1 --- [main] o.e.App : imposible\n"
    )

    assert _ranges(result) == [(1, 2)]
    assert result.events[0].level is Severity.INFO
    assert result.unparsed_lines == 0


# --- Multilínea -------------------------------------------------------------------------


def test_blank_lines_inside_and_after_event() -> None:
    result = _parse(
        "2026-10-28T10:15:02.123Z ERROR 1 --- [main] o.e.App : boom\n"
        "\n"
        "java.lang.IllegalStateException: boom\n"
        "    at o.e.App.run(App.java:10)\n"
        "\n"
        "   \n"
    )

    assert (result.total_lines, result.unparsed_lines, result.blank_lines) == (6, 0, 2)
    assert _ranges(result) == [(1, 4)]
    assert result.events[0].exception_type == "java.lang.IllegalStateException"


def test_blank_line_between_headers_is_not_part_of_event() -> None:
    result = _parse(
        "2026-10-28T10:15:02.123Z INFO 1 --- [main] o.e.App : a\n"
        "\n"
        "2026-10-28T10:15:03.123Z INFO 1 --- [main] o.e.App : b\n"
    )

    assert _ranges(result) == [(1, 1), (3, 3)]
    assert result.blank_lines == 1


def test_caused_by_does_not_replace_first_exception() -> None:
    event = _only_event(
        "2026-10-28T10:15:02.123Z ERROR 1 --- [main] o.e.Repo : Could not save\n"
        "org.springframework.dao.DataAccessResourceFailureException: Could not open connection\n"
        "    at o.e.Repo.save(Repo.java:42)\n"
        "Caused by: java.net.ConnectException: Connection refused\n"
        "    at java.base/sun.nio.ch.Net.connect0(Native Method)\n"
        "    ... 12 more\n"
    )

    assert event.exception_type == "org.springframework.dao.DataAccessResourceFailureException"
    assert (event.line_start, event.line_end) == (1, 6)


def test_stack_lines_without_exception_line_give_no_exception_type() -> None:
    event = _only_event(
        "2026-10-28T10:15:02.123Z ERROR 1 --- [main] o.e.App : failed\n"
        "    at o.e.App.run(App.java:10)\n"
        "Caused by: java.net.ConnectException: Connection refused\n"
        "    ... 3 more\n"
    )

    assert event.exception_type is None
    assert event.line_end == 4


def test_exception_without_message_and_inner_class() -> None:
    event = _only_event(
        "2026-10-28T10:15:02.123Z ERROR 1 --- [main] o.e.App : failed\n"
        "com.example.Outer$InnerException\n"
    )

    assert event.exception_type == "com.example.Outer$InnerException"


@pytest.mark.parametrize(
    "continuation",
    ["server.port: 8080", "application.properties", "docs.example.com", "e.g: valor"],
)
def test_property_like_continuation_is_not_an_exception(continuation: str) -> None:
    # Hallazgo QA T10: el último segmento debe ser una Clase (mayúscula inicial).
    event = _only_event(
        "2026-10-28T10:15:02.123Z INFO 1 --- [main] o.e.App : Config\n" + continuation + "\n"
    )

    assert event.exception_type is None
    assert event.line_end == 2


def test_continuation_text_is_not_copied_to_message() -> None:
    event = _only_event(
        "2026-10-28T10:15:02.123Z ERROR 1 --- [main] o.e.App : header only\n"
        "java.lang.RuntimeException: secret detail\n"
    )

    assert event.message == "header only"


def test_adding_stack_trace_does_not_add_events() -> None:
    header = "2026-10-28T10:15:02.123Z ERROR 1 --- [main] o.e.App : boom\n"
    trace = "java.lang.IllegalStateException: boom\n    at o.e.App.run(App.java:10)\n"

    plain = _parse(header + header)
    with_trace = _parse(header + trace + header + trace)

    assert len(with_trace.events) == len(plain.events) == 2
    assert with_trace.unparsed_lines == plain.unparsed_lines == 0


# --- Falsos positivos ---------------------------------------------------------------------


@pytest.mark.parametrize(
    "line",
    [
        "2026-10-28 10:15:02,123 - app.orders - ERROR - Query failed",
        '192.0.2.10 - - [28/Oct/2026:10:15:02 +0100] "GET /orders HTTP/1.1" 200 320 "-" "Test/1.0"',
        '{"timestamp":"2026-10-28T10:15:02Z","level":"ERROR","message":"Database timeout"}',
    ],
)
def test_other_formats_produce_no_events(line: str) -> None:
    result = _parse(line)

    assert result.events == ()
    assert result.unparsed_lines == 1
