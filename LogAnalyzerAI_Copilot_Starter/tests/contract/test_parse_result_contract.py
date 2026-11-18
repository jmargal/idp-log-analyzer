"""Contrato C2: líneas físicas, ParseResult y build_parse_result (RB-012..015, RB-021)."""

import pytest

from app.domain.events import DetectedFormat, NormalizedLogEvent, Severity
from app.parsers.base import ParseResult, build_parse_result, split_lines
from tests.contract.conformance import assert_conforms, assert_robust_against_adversarial_input
from tests.contract.fakes import PrefixParser

FMT = DetectedFormat.SPRING_BOOT


def event(start: int, end: int, fmt: DetectedFormat = FMT) -> NormalizedLogEvent:
    return NormalizedLogEvent(
        timestamp=None,
        level=Severity.ERROR,
        source_format=fmt,
        message="msg",
        line_start=start,
        line_end=end,
    )


# --- split_lines ---


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("", []),
        ("a", ["a"]),
        ("a\nb\n", ["a", "b"]),
        ("a\r\nb\r\n", ["a", "b"]),
        ("a\n\n", ["a", ""]),
        ("\n", [""]),
        ("\ufeffa\nb", ["a", "b"]),
        ("a\rb", ["a\rb"]),
        ("a\u2028b", ["a\u2028b"]),
    ],
)
def test_split_lines(text: str, expected: list[str]) -> None:
    assert split_lines(text) == expected


# --- Contabilidad de líneas ---


def test_multiline_event_orphan_and_blank_lines_are_counted_separately() -> None:
    lines = ["huérfana", "HEADER", "    at a", "    at b", "", "HEADER 2"]

    result = build_parse_result(FMT, lines, [event(2, 4), event(6, 6)])

    assert result.total_lines == 6
    assert len(result.events) == 2
    assert result.covered_lines == 4
    assert result.unparsed_lines == 1
    assert result.blank_lines == 1


def test_blank_lines_inside_an_event_belong_to_the_event() -> None:
    lines = ["HEADER", "", "    at a"]

    result = build_parse_result(FMT, lines, [event(1, 3)])

    assert (result.covered_lines, result.unparsed_lines, result.blank_lines) == (3, 0, 0)


def test_without_events_every_non_blank_line_is_unparsed() -> None:
    result = build_parse_result(FMT, ["x", "", "y"], [])

    assert (result.unparsed_lines, result.blank_lines, result.events) == (2, 1, ())


def test_events_on_first_and_last_line_are_valid() -> None:
    result = build_parse_result(FMT, ["A", "B", "C"], [event(1, 1), event(3, 3)])

    assert result.unparsed_lines == 1


def test_empty_input_produces_empty_result() -> None:
    result = build_parse_result(FMT, [], [])

    assert (result.total_lines, result.unparsed_lines, result.blank_lines) == (0, 0, 0)


@pytest.mark.parametrize(("start", "end"), [(1, 2), (2, 3)])
def test_event_cannot_start_or_end_on_blank_line(start: int, end: int) -> None:
    with pytest.raises(ValueError, match="línea no vacía"):
        build_parse_result(FMT, ["A", "", "B"], [event(start, end)])


def test_event_beyond_total_lines_is_rejected() -> None:
    with pytest.raises(ValueError, match="excede"):
        build_parse_result(FMT, ["A"], [event(1, 2)])


@pytest.mark.parametrize("events", [[event(1, 2), event(2, 3)], [event(3, 3), event(1, 1)]])
def test_overlapping_or_unordered_events_are_rejected(events: list[NormalizedLogEvent]) -> None:
    with pytest.raises(ValueError, match="desordenados o solapados"):
        build_parse_result(FMT, ["A", "B", "C"], events)


def test_event_of_other_format_is_rejected() -> None:
    with pytest.raises(ValueError, match="source_format"):
        build_parse_result(FMT, ["A"], [event(1, 1, DetectedFormat.JSON_LINES)])


@pytest.mark.parametrize(
    ("total", "unparsed", "blank"),
    [(3, 0, 0), (1, 1, 0), (2, -1, 2)],
)
def test_direct_construction_with_inconsistent_counts_is_rejected(
    total: int, unparsed: int, blank: int
) -> None:
    with pytest.raises(ValueError):
        ParseResult(
            source_format=FMT,
            events=(event(1, 1),),
            total_lines=total,
            unparsed_lines=unparsed,
            blank_lines=blank,
        )


# --- Conformidad del helper compartido (lo usarán los cuatro parsers) ---


@pytest.mark.parametrize("multiline", [False, True])
def test_reference_fake_parser_conforms(multiline: bool) -> None:
    parser = PrefixParser(FMT, "A|", multiline=multiline)
    lines = ["intro", "A|uno", "  cont", "", "A|dos"]

    result = assert_conforms(parser, lines)
    assert_robust_against_adversarial_input(parser)

    assert len(result.events) == 2
    expected_unparsed = 1 if multiline else 2
    assert result.unparsed_lines == expected_unparsed


def test_adding_a_blank_line_never_creates_an_event() -> None:
    parser = PrefixParser(FMT, "A|", multiline=True)
    lines = ["A|uno", "  cont"]

    before = parser.parse(lines)
    after = parser.parse([*lines, ""])

    assert len(after.events) == len(before.events)
    assert after.unparsed_lines == before.unparsed_lines
    assert after.blank_lines == before.blank_lines + 1


def test_adding_continuation_lines_does_not_increase_event_count() -> None:
    parser = PrefixParser(FMT, "A|", multiline=True)

    short = parser.parse(["A|error"])
    long = parser.parse(["A|error", "Traceback", "  File x", "ValueError: y"])

    assert len(long.events) == len(short.events) == 1
    assert (long.events[0].line_start, long.events[0].line_end) == (1, 4)
