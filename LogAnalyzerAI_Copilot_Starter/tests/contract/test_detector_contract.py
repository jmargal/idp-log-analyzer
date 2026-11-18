"""Contrato de selección de parser (ADR-004, RB-008..010, anexo §18.4) con parsers falsos."""

from typing import Any

import pytest

from app.core.errors import AppError, ErrorCode
from app.domain.events import DetectedFormat, LogFormat
from app.parsers.base import LogParser
from app.parsers.detector import (
    detect_format,
    detection_sample,
    parse_log,
)
from tests.contract.fakes import PrefixParser

SPRING = DetectedFormat.SPRING_BOOT
PYTHON = DetectedFormat.PYTHON_LOGGING

REGISTRY: dict[DetectedFormat, LogParser] = {
    SPRING: PrefixParser(SPRING, "S|", multiline=True),
    PYTHON: PrefixParser(PYTHON, "P|", multiline=True),
}


def raises_code(code: ErrorCode) -> Any:
    return pytest.raises(AppError, match=f"^{code.value}$")


def test_auto_detects_the_only_plausible_format() -> None:
    assert detect_format(["S|uno", "  at x", "S|dos"], REGISTRY) is SPRING


def test_auto_without_plausible_format_is_unsupported() -> None:
    with raises_code(ErrorCode.UNSUPPORTED_LOG_FORMAT) as info:
        detect_format(["texto libre", "otra línea"], REGISTRY)

    assert info.value.details["supported_formats"] == [f.value for f in DetectedFormat]


def test_auto_with_two_plausible_formats_is_ambiguous() -> None:
    registry: dict[DetectedFormat, LogParser] = {
        SPRING: PrefixParser(SPRING, "X|"),
        PYTHON: PrefixParser(PYTHON, "X|"),
    }

    with raises_code(ErrorCode.AMBIGUOUS_LOG_FORMAT) as info:
        detect_format(["X|uno", "X|dos"], registry)

    assert info.value.details["candidate_formats"] == ["SPRING_BOOT", "PYTHON_LOGGING"]


def test_low_coverage_is_not_plausible() -> None:
    registry: dict[DetectedFormat, LogParser] = {SPRING: PrefixParser(SPRING, "S|")}
    lines = ["S|uno", "a", "b", "c"]  # cobertura 1/4 < 0.5

    with raises_code(ErrorCode.UNSUPPORTED_LOG_FORMAT):
        detect_format(lines, registry)


def test_coverage_at_threshold_is_plausible() -> None:
    registry: dict[DetectedFormat, LogParser] = {SPRING: PrefixParser(SPRING, "S|")}

    assert detect_format(["S|uno", "basura"], registry) is SPRING


def test_blank_lines_do_not_count_for_coverage() -> None:
    registry: dict[DetectedFormat, LogParser] = {SPRING: PrefixParser(SPRING, "S|")}

    assert detect_format(["S|uno", "", "", "", "basura"], registry) is SPRING


@pytest.mark.parametrize("lines", [[], [""], ["  ", "\t"]])
def test_blank_input_is_empty_file(lines: list[str]) -> None:
    with raises_code(ErrorCode.EMPTY_FILE):
        detect_format(lines, REGISTRY)


def test_detection_uses_all_lines_from_first_non_blank_line() -> None:
    lines = ["", "", *[f"l{index}" for index in range(250)]]

    sample = detection_sample(lines)

    assert len(sample) == 250
    assert sample[0] == "l0"


def test_evidence_after_long_preamble_is_detected() -> None:
    lines = ["basura"] * 580 + ["S|uno"] * 10

    assert detect_format(lines, REGISTRY) is SPRING


def test_auto_parses_the_whole_file_after_detection() -> None:
    lines = ["S|uno", *(["S|n"] * 210)]

    result = parse_log(lines, LogFormat.AUTO, REGISTRY)

    assert result.source_format is SPRING
    assert result.total_lines == len(lines)
    assert len(result.events) == len(lines)


def test_explicit_format_never_falls_back_to_another_parser() -> None:
    with raises_code(ErrorCode.FORMAT_MISMATCH):
        parse_log(["S|uno", "S|dos"], LogFormat.PYTHON_LOGGING, REGISTRY)


def test_explicit_format_accepts_partial_parsing() -> None:
    registry: dict[DetectedFormat, LogParser] = {SPRING: PrefixParser(SPRING, "S|")}

    result = parse_log(["S|uno", "a", "b", "c"], LogFormat.SPRING_BOOT, registry)

    assert len(result.events) == 1
    assert result.unparsed_lines == 3


def test_registry_with_wrong_parser_is_a_programming_error() -> None:
    registry: dict[DetectedFormat, LogParser] = {SPRING: PrefixParser(PYTHON, "S|")}

    with pytest.raises(ValueError, match="Registro inconsistente"):
        parse_log(["S|uno"], LogFormat.SPRING_BOOT, registry)


def test_detection_is_deterministic() -> None:
    lines = ["P|uno", "Traceback", "P|dos"]

    assert {detect_format(lines, REGISTRY) for _ in range(5)} == {PYTHON}
