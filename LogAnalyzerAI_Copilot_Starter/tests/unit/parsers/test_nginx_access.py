"""Tests del parser NGINX_ACCESS (T08): RB-016..RB-023 y gramática `combined` de ADR-010."""

from collections import Counter
from dataclasses import fields
from datetime import UTC, datetime
from pathlib import Path

import pytest

from app.domain.events import DetectedFormat, NormalizedLogEvent, Severity
from app.parsers.base import LogParser, ParseResult, split_lines
from app.parsers.nginx_access import NginxAccessParser
from tests.contract.conformance import (
    assert_conforms,
    assert_robust_against_adversarial_input,
)

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


def _line(
    *,
    addr: str = "192.0.2.10",
    user: str = "-",
    time: str = "28/Oct/2026:10:15:02 +0100",
    request: str = "GET /orders HTTP/1.1",
    status: str = "200",
    size: str = "320",
    referer: str = "-",
    agent: str = "Test/1.0",
) -> str:
    return f'{addr} - {user} [{time}] "{request}" {status} {size} "{referer}" "{agent}"'


def _parse(text: str) -> ParseResult:
    parser: LogParser = NginxAccessParser()
    return assert_conforms(parser, split_lines(text))


def _parse_fixture(name: str) -> ParseResult:
    return _parse((FIXTURES / name).read_text(encoding="utf-8"))


def _only_event(text: str) -> NormalizedLogEvent:
    result = _parse(text)
    assert len(result.events) == 1
    return result.events[0]


def _assert_unparsed(text: str) -> None:
    result = _parse(text)
    assert result.events == ()
    assert result.unparsed_lines == 1


def _levels(result: ParseResult) -> Counter[Severity]:
    return Counter(event.level for event in result.events)


def _assert_fragments_absent(result: ParseResult, fragments: list[str]) -> None:
    for event in result.events:
        for field in fields(event):
            rendered = str(getattr(event, field.name))
            for fragment in fragments:
                assert fragment not in rendered, f"{fragment!r} filtrado en {field.name}"


def test_satisfies_log_parser_protocol() -> None:
    parser: LogParser = NginxAccessParser()
    assert parser.source_format is DetectedFormat.NGINX_ACCESS


def test_robust_against_adversarial_input() -> None:
    assert_robust_against_adversarial_input(NginxAccessParser())


# --- Muestras y fixtures de TEST_DATA_MATRIX ----------------------------------------------


def test_matrix_sample_combined() -> None:
    result = _parse(
        '192.0.2.10 - - [28/Oct/2026:10:15:02 +0100] "GET /orders HTTP/1.1" 200 320 "-" '
        '"Test/1.0"\n'
        '192.0.2.11 - - [28/Oct/2026:10:15:03 +0100] "GET /missing HTTP/1.1" 404 10 "-" '
        '"Test/1.0"\n'
        '192.0.2.12 - - [28/Oct/2026:10:15:04 +0100] "POST /orders HTTP/1.1" 500 4 "-" '
        '"Test/1.0"\n'
    )

    assert (result.total_lines, result.unparsed_lines, result.blank_lines) == (3, 0, 0)
    assert len(result.events) == 3
    assert _levels(result) == {Severity.INFO: 1, Severity.WARN: 1, Severity.ERROR: 1}
    assert [event.timestamp for event in result.events] == [
        datetime(2026, 10, 28, 9, 15, 2, tzinfo=UTC),
        datetime(2026, 10, 28, 9, 15, 3, tzinfo=UTC),
        datetime(2026, 10, 28, 9, 15, 4, tzinfo=UTC),
    ]
    assert all(event.has_zoned_timestamp for event in result.events)
    assert sum(event.is_issue for event in result.events) == 2
    _assert_fragments_absent(result, ["192.0.2.", "Test/1.0"])


def test_fixture_combined_matches_matrix_oracle() -> None:
    result = _parse_fixture("nginx_combined.log")

    assert (result.total_lines, result.unparsed_lines, result.blank_lines) == (5, 0, 0)
    assert _levels(result) == {Severity.INFO: 2, Severity.WARN: 1, Severity.ERROR: 2}
    assert [(event.line_start, event.line_end) for event in result.events] == [
        (1, 1),
        (2, 2),
        (3, 3),
        (4, 4),
        (5, 5),
    ]
    assert [event.http_status for event in result.events] == [200, 301, 404, 500, 503]
    assert [event.message for event in result.events] == [
        "GET /orders 200",
        "GET /old-orders 301",
        "GET /missing 404",
        "POST /orders 500",
        "GET /health 503",
    ]
    assert result.events[4].timestamp == datetime(2026, 10, 28, 9, 15, 6, tzinfo=UTC)
    for event in result.events:
        assert (event.logger, event.service, event.exception_type) == (None, None, None)
    _assert_fragments_absent(
        result, ["192.0.2.", "198.51.100.", "203.0.113.", "shop.example.com", "Test/1.0"]
    )


def test_fixture_routes_strips_query_and_keeps_no_sensitive_data() -> None:
    result = _parse_fixture("nginx_routes.log")

    assert (result.total_lines, result.unparsed_lines, result.blank_lines) == (4, 0, 0)
    assert _levels(result) == {Severity.WARN: 3, Severity.ERROR: 1}
    assert [(e.http_method, e.http_path, e.http_status) for e in result.events] == [
        ("GET", "/api/orders/search", 404),
        ("GET", "/api/orders/search", 404),
        ("GET", "/api/orders/search", 404),
        ("POST", "/api/payments", 500),
    ]
    assert len({(e.http_method, e.http_path, e.http_status) for e in result.events}) == 2
    _assert_fragments_absent(
        result,
        [
            "secret123",
            "token",
            "a@example.com",
            "q=shoes",
            "?",
            "192.0.2.",
            "198.51.100.30",
            "referer.example.org",
            "Mozilla",
            "SyntheticAgent",
        ],
    )


# --- Clasificación por status (RB-018) ----------------------------------------------------


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        ("100", Severity.INFO),
        ("199", Severity.INFO),
        ("200", Severity.INFO),
        ("399", Severity.INFO),
        ("400", Severity.WARN),
        ("499", Severity.WARN),
        ("500", Severity.ERROR),
        ("599", Severity.ERROR),
    ],
)
def test_status_boundaries(status: str, expected: Severity) -> None:
    event = _only_event(_line(status=status))

    assert event.level is expected
    assert event.http_status == int(status)
    assert event.message == f"GET /orders {status}"


@pytest.mark.parametrize("status", ["000", "099", "600", "1000", "abc", "20", "-"])
def test_invalid_status_is_unparsed(status: str) -> None:
    _assert_unparsed(_line(status=status))


# --- Request -------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "request_text",
    [
        "-",
        "",
        r"\x16\x03\x01",
        "GET http://evil/ HTTP/1.1",
        "CONNECT host.example:443 HTTP/1.1",
        "OPTIONS * HTTP/1.1",
        "get /orders HTTP/1.1",
        "GET /orders",
        "GET /orders HTTP/1.1 extra",
        "GET /a b HTTP/1.1",
        "GET /orders FTP/1.0",
    ],
)
def test_invalid_request_keeps_event_without_http_fields(request_text: str) -> None:
    event = _only_event(_line(request=request_text, status="400"))

    assert (event.http_method, event.http_path) == (None, None)
    assert event.http_status == 400
    assert event.level is Severity.WARN
    assert event.message == "<invalid-request> 400"


@pytest.mark.parametrize(
    ("request_text", "method", "path"),
    [
        ("GET /docs#frag HTTP/1.1", "GET", "/docs"),
        ("GET /a?b=1#c HTTP/1.1", "GET", "/a"),
        ("GET /a#b?c HTTP/1.1", "GET", "/a"),
        ("GET /?token=x HTTP/1.1", "GET", "/"),
        ("PATCH /orders/42 HTTP/2.0", "PATCH", "/orders/42"),
        ("OPTIONS /orders HTTP/2", "OPTIONS", "/orders"),
        ("DELETE /orders/42 HTTP/1.0", "DELETE", "/orders/42"),
    ],
)
def test_valid_request_extracts_method_and_path(request_text: str, method: str, path: str) -> None:
    event = _only_event(_line(request=request_text))

    assert (event.http_method, event.http_path) == (method, path)
    assert event.message == f"{method} {path} 200"


# --- Fechas (RB-019) ------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("time", "expected"),
    [
        ("28/Oct/2026:10:15:02 -0500", datetime(2026, 10, 28, 15, 15, 2, tzinfo=UTC)),
        ("28/Oct/2026:10:15:02 +0000", datetime(2026, 10, 28, 10, 15, 2, tzinfo=UTC)),
        ("28/Oct/2026:00:30:00 +0130", datetime(2026, 10, 27, 23, 0, 0, tzinfo=UTC)),
        ("29/Feb/2028:12:00:00 +2359", datetime(2028, 2, 28, 12, 1, 0, tzinfo=UTC)),
        ("01/Jan/2026:00:00:00 +0000", datetime(2026, 1, 1, tzinfo=UTC)),
        ("31/Dec/2026:23:59:59 +0000", datetime(2026, 12, 31, 23, 59, 59, tzinfo=UTC)),
    ],
)
def test_timestamp_is_converted_to_utc(time: str, expected: datetime) -> None:
    event = _only_event(_line(time=time))

    assert event.timestamp == expected
    assert event.timestamp is not None
    assert event.timestamp.utcoffset() is not None
    assert event.timestamp.tzinfo is UTC


@pytest.mark.parametrize(
    "time",
    [
        # Nginx escribe siempre el mes con mayúscula inicial (`Oct`): se rechazan otras grafías.
        "28/oct/2026:10:15:02 +0100",
        "28/OCT/2026:10:15:02 +0100",
        "28/Okt/2026:10:15:02 +0100",
        "28/10/2026:10:15:02 +0100",
        "31/Feb/2026:10:15:02 +0100",
        "29/Feb/2026:10:15:02 +0100",
        "28/Oct/2026:24:00:00 +0100",
        "28/Oct/2026:10:60:00 +0100",
        "28/Oct/2026:10:15:60 +0100",
        "28/Oct/2026:10:15:02 +2400",
        "28/Oct/2026:10:15:02 +0160",
        "28/Oct/2026:10:15:02 +01:00",
        "28/Oct/2026:10:15:02",
        "28/Oct/2026 10:15:02 +0100",
    ],
)
def test_impossible_or_foreign_date_is_unparsed(time: str) -> None:
    _assert_unparsed(_line(time=time))


# --- Campos auxiliares y privacidad ---------------------------------------------------------


def test_dash_body_bytes_is_accepted() -> None:
    event = _only_event(_line(size="-", status="304"))

    assert event.http_status == 304
    assert event.level is Severity.INFO


def test_remote_user_is_accepted_but_not_kept() -> None:
    result = _parse(_line(user="frank.miller"))

    assert len(result.events) == 1
    _assert_fragments_absent(result, ["frank.miller"])


def test_ipv6_remote_addr_is_accepted_but_not_kept() -> None:
    result = _parse(_line(addr="2001:db8::1"))

    assert len(result.events) == 1
    _assert_fragments_absent(result, ["2001:db8"])


def test_referer_and_agent_with_spaces_are_accepted() -> None:
    result = _parse(
        _line(referer="https://ref.example.com/a?b=c", agent="Mozilla/5.0 (Windows NT 10.0)")
    )

    assert len(result.events) == 1
    _assert_fragments_absent(result, ["ref.example.com", "Mozilla", "Windows"])


@pytest.mark.parametrize(
    "line",
    [
        _line(user="two words"),
        _line(size="12a"),
        _line() + " ",
        " " + _line(),
        _line() + ' "extra"',
        _line().replace(" - - ", " -- "),
    ],
)
def test_malformed_structure_is_unparsed(line: str) -> None:
    _assert_unparsed(line)


# --- Contabilidad de líneas -------------------------------------------------------------------


def test_orphan_and_blank_lines_are_counted() -> None:
    result = _parse(
        "\n"
        + _line(status="200")
        + "\n"
        + "basura entre líneas válidas\n"
        + "   \n"
        + _line(status="404")
        + "\n"
        + "\t\n"
        + "otra basura\n"
        + _line(status="500")
        + "\n"
    )

    assert (result.total_lines, result.unparsed_lines, result.blank_lines) == (8, 2, 3)
    assert [(event.line_start, event.line_end) for event in result.events] == [
        (2, 2),
        (5, 5),
        (8, 8),
    ]
    assert _levels(result) == {Severity.INFO: 1, Severity.WARN: 1, Severity.ERROR: 1}


def test_crlf_lines_are_parsed() -> None:
    result = _parse(_line() + "\r\n" + _line(status="503") + "\r\n")

    assert len(result.events) == 2
    assert result.unparsed_lines == 0


# --- Falsos positivos -------------------------------------------------------------------------


@pytest.mark.parametrize(
    "line",
    [
        "2026-10-28T10:15:02.123Z ERROR 1234 --- [orders] [main] o.example.OrderService : "
        "Query failed",
        "2026-10-28 10:15:02,123 - app.orders - ERROR - Query failed",
        '{"timestamp":"2026-10-28T10:15:02Z","level":"ERROR","message":"x"}',
        # Formato `common` (sin referer ni user-agent): ADR-010 solo cubre `combined`.
        '192.0.2.10 - - [28/Oct/2026:10:15:02 +0100] "GET / HTTP/1.1" 200 320',
        "2026/10/28 10:15:02 [error] 1234#0: *1 open() failed",
    ],
)
def test_other_formats_produce_no_events(line: str) -> None:
    _assert_unparsed(line)
