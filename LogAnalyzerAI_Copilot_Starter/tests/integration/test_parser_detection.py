"""T10: detección AUTO y formato explícito con los cuatro parsers reales (ADR-004, RB-007..010)."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from app.core.errors import AppError, ErrorCode
from app.domain.events import DetectedFormat, LogFormat
from app.parsers.base import split_lines
from app.parsers.detector import detect_format, parse_log
from app.parsers.generic import GenericParser
from app.parsers.registry import DEFAULT_PARSERS
from tests.contract.conformance import assert_conforms, assert_robust_against_adversarial_input

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
EXAMPLES = FIXTURES.parents[1] / "examples"

FIXTURE_FORMATS: dict[str, DetectedFormat] = {
    "spring_simple.log": DetectedFormat.SPRING_BOOT,
    "spring_stacktrace.log": DetectedFormat.SPRING_BOOT,
    "spring_orphan.log": DetectedFormat.SPRING_BOOT,
    "python_simple.log": DetectedFormat.PYTHON_LOGGING,
    "python_traceback.log": DetectedFormat.PYTHON_LOGGING,
    "nginx_combined.log": DetectedFormat.NGINX_ACCESS,
    "nginx_routes.log": DetectedFormat.NGINX_ACCESS,
    "json_lines_valid.jsonl": DetectedFormat.JSON_LINES,
    "json_lines_partial.jsonl": DetectedFormat.JSON_LINES,
}

NGINX_LINE = '192.0.2.10 - - [28/Oct/2026:10:15:02 +0100] "GET /orders HTTP/1.1" 200 320 "-" "T/1"'
JSON_LINE = '{"timestamp":"2026-10-28T10:15:02Z","level":"ERROR","message":"Database timeout"}'
SPRING_LINE = "2026-10-28T10:15:02.123Z ERROR 1234 --- [orders] [main] o.e.OrderService : Failed"
PYTHON_LINE = "2026-10-28 10:15:02,123 - app.orders - ERROR - Query failed"


@pytest.mark.parametrize(
    ("header", "expected"),
    [
        (SPRING_LINE, DetectedFormat.SPRING_BOOT),
        (PYTHON_LINE, DetectedFormat.PYTHON_LOGGING),
        (NGINX_LINE, DetectedFormat.NGINX_ACCESS),
        (JSON_LINE, DetectedFormat.JSON_LINES),
        (
            "9 Jun 2025 22:52:06,891 [main] ERROR example.Service:27 - Fallo sintetico",
            DetectedFormat.SPRING_BOOT,
        ),
    ],
)
def test_auto_recognizes_known_formats_after_long_preamble(
    header: str, expected: DetectedFormat
) -> None:
    preamble = [f"OpcionJVM{index}=valor" for index in range(580)]
    lines = [*preamble, header]

    result = parse_log(lines, LogFormat.AUTO, DEFAULT_PARSERS)

    assert result.source_format is expected
    assert len(result.events) == 1
    assert result.events[0].line_start == 581
    assert result.unparsed_lines == len(preamble)


def test_auto_unknown_text_is_generic_without_invented_fields() -> None:
    lines = ["inicio libre", "", "el mensaje contiene error pero no tiene nivel"]

    result = parse_log(lines, LogFormat.AUTO, DEFAULT_PARSERS)

    assert result.source_format.value == "GENERIC"
    assert [event.message for event in result.events] == [lines[0], lines[2]]
    assert [(event.line_start, event.line_end) for event in result.events] == [(1, 1), (3, 3)]
    assert result.blank_lines == 1
    assert result.unparsed_lines == 0
    for event in result.events:
        assert event.level.value == "UNKNOWN"
        assert event.timestamp is None
        assert not event.is_issue
        assert event.logger is event.service is event.exception_type is None
        assert event.http_status is None
        assert event.http_method is event.http_path is None


def load(name: str) -> list[str]:
    return split_lines((FIXTURES / name).read_text(encoding="utf-8"))


def raises_code(code: ErrorCode) -> pytest.RaisesExc[AppError]:
    return pytest.raises(AppError, match=f"^{code.value}$")


def test_generic_parser_conforms_and_handles_adversarial_text() -> None:
    parser = GenericParser()
    assert_conforms(parser, ["texto", "", "otra linea"])
    assert_robust_against_adversarial_input(parser)


def test_registry_contains_every_supported_format() -> None:
    assert set(DEFAULT_PARSERS) == set(DetectedFormat)
    for source_format, parser in DEFAULT_PARSERS.items():
        assert parser.source_format is source_format


def test_registry_is_read_only() -> None:
    with pytest.raises(TypeError):
        DEFAULT_PARSERS[DetectedFormat.JSON_LINES] = DEFAULT_PARSERS[  # type: ignore[index]
            DetectedFormat.NGINX_ACCESS
        ]


@pytest.mark.parametrize(("name", "expected"), FIXTURE_FORMATS.items())
def test_auto_detects_every_fixture_with_its_own_parser(
    name: str, expected: DetectedFormat
) -> None:
    lines = load(name)

    result = parse_log(lines, LogFormat.AUTO, DEFAULT_PARSERS)

    assert result.source_format is expected
    assert result == DEFAULT_PARSERS[expected].parse(lines)


@pytest.mark.parametrize(("name", "expected"), FIXTURE_FORMATS.items())
def test_explicit_correct_format_matches_auto(name: str, expected: DetectedFormat) -> None:
    lines = load(name)

    explicit = parse_log(lines, LogFormat(expected.value), DEFAULT_PARSERS)

    assert explicit == parse_log(lines, LogFormat.AUTO, DEFAULT_PARSERS)


@pytest.mark.parametrize(
    ("name", "expected", "total_lines", "total_events", "unparsed_lines"),
    [
        ("spring_boot.log", DetectedFormat.SPRING_BOOT, 6, 4, 0),
        ("python_logging.log", DetectedFormat.PYTHON_LOGGING, 7, 3, 0),
        ("nginx_access.log", DetectedFormat.NGINX_ACCESS, 5, 5, 0),
        ("json_lines.jsonl", DetectedFormat.JSON_LINES, 4, 4, 0),
        ("json_lines_partial.jsonl", DetectedFormat.JSON_LINES, 3, 2, 1),
    ],
)
def test_examples_match_the_documented_results(
    name: str,
    expected: DetectedFormat,
    total_lines: int,
    total_events: int,
    unparsed_lines: int,
) -> None:
    path = EXAMPLES / name
    result = parse_log(
        split_lines(path.read_text(encoding="utf-8-sig")), LogFormat.AUTO, DEFAULT_PARSERS
    )

    assert result.source_format is expected
    assert result.total_lines == total_lines
    assert len(result.events) == total_events
    assert result.unparsed_lines == unparsed_lines


def run_example(cwd: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(EXAMPLES / "parse_logs.py"), *arguments],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
    )


def test_example_script_defaults_to_spring_from_any_directory(tmp_path: Path) -> None:
    completed = run_example(tmp_path)

    assert completed.returncode == 0, completed.stderr
    result = json.loads(completed.stdout)
    assert result["detected_format"] == "SPRING_BOOT"
    assert result["total_events"] == 4
    assert result["events"][2]["exception_type"] == "java.sql.SQLTimeoutException"
    assert (result["events"][2]["line_start"], result["events"][2]["line_end"]) == (3, 5)


@pytest.mark.parametrize("requested", ["AUTO", "NGINX_ACCESS"])
def test_example_script_accepts_file_and_format(tmp_path: Path, requested: str) -> None:
    completed = run_example(tmp_path, str(EXAMPLES / "nginx_access.log"), "--format", requested)

    assert completed.returncode == 0, completed.stderr
    result = json.loads(completed.stdout)
    assert result["detected_format"] == "NGINX_ACCESS"
    assert result["total_events"] == 5


def test_example_script_reports_format_mismatch_without_traceback(tmp_path: Path) -> None:
    completed = run_example(tmp_path, str(EXAMPLES / "nginx_access.log"), "--format", "JSON_LINES")

    assert completed.returncode == 1
    assert "FORMAT_MISMATCH" in completed.stderr
    assert "Traceback" not in completed.stderr
    assert completed.stdout == ""


@pytest.mark.parametrize(
    ("case", "expected"),
    [
        ("missing", "No se pudo leer"),
        ("encoding", "UTF-8"),
        ("size", "2 MiB"),
        ("empty", "EMPTY_FILE"),
    ],
)
def test_example_script_rejects_invalid_input(tmp_path: Path, case: str, expected: str) -> None:
    path = tmp_path / "input.log"
    if case == "encoding":
        path.write_bytes(b"\xff")
    elif case == "size":
        path.write_bytes(b"x" * (2_097_152 + 1))
    elif case == "empty":
        path.write_bytes(b"")

    completed = run_example(tmp_path, str(path))

    assert completed.returncode == 1
    assert expected in completed.stderr
    assert "Traceback" not in completed.stderr
    assert completed.stdout == ""


@pytest.mark.parametrize(
    ("name", "wrong"),
    [
        (name, wrong)
        for name, expected in FIXTURE_FORMATS.items()
        for wrong in DetectedFormat
        if wrong is not expected and wrong is not DetectedFormat.GENERIC
    ],
)
def test_explicit_wrong_format_is_mismatch_without_fallback(
    name: str, wrong: DetectedFormat
) -> None:
    with raises_code(ErrorCode.FORMAT_MISMATCH):
        parse_log(load(name), LogFormat(wrong.value), DEFAULT_PARSERS)


def test_unknown_text_is_generic() -> None:
    assert detect_format(load("unknown.txt"), DEFAULT_PARSERS) is DetectedFormat.GENERIC


def test_interleaved_spring_and_python_is_ambiguous() -> None:
    with raises_code(ErrorCode.AMBIGUOUS_LOG_FORMAT) as info:
        detect_format(load("ambiguous.txt"), DEFAULT_PARSERS)

    assert info.value.details["candidate_formats"] == ["SPRING_BOOT", "PYTHON_LOGGING"]


def test_ambiguous_file_can_be_processed_with_explicit_format() -> None:
    result = parse_log(load("ambiguous.txt"), LogFormat.SPRING_BOOT, DEFAULT_PARSERS)

    # RB-013: las líneas Python quedan como continuación del encabezado Spring previo.
    assert [(e.line_start, e.line_end) for e in result.events] == [(1, 2), (3, 4)]


# --- Umbral de cobertura (50 %) con parsers reales de una línea por evento ---


def test_half_nginx_half_json_is_ambiguous_at_threshold() -> None:
    with raises_code(ErrorCode.AMBIGUOUS_LOG_FORMAT) as info:
        detect_format([NGINX_LINE, JSON_LINE], DEFAULT_PARSERS)

    assert info.value.details["candidate_formats"] == ["NGINX_ACCESS", "JSON_LINES"]


def test_coverage_exactly_at_threshold_is_detected() -> None:
    assert detect_format([NGINX_LINE, "basura"], DEFAULT_PARSERS) is DetectedFormat.NGINX_ACCESS


def test_coverage_below_threshold_is_generic() -> None:
    assert (
        detect_format([NGINX_LINE, "basura", "más basura"], DEFAULT_PARSERS)
        is DetectedFormat.GENERIC
    )


def test_explicit_format_accepts_coverage_below_threshold() -> None:
    lines = [NGINX_LINE, "basura", "más basura"]

    result = parse_log(lines, LogFormat.NGINX_ACCESS, DEFAULT_PARSERS)

    assert (len(result.events), result.unparsed_lines) == (1, 2)


# --- Deteccion sin limite de preambulo (ADR-037) ---


def test_evidence_after_long_preamble_is_detected() -> None:
    lines = ["texto libre"] * 580 + [NGINX_LINE] * 50

    assert detect_format(lines, DEFAULT_PARSERS) is DetectedFormat.NGINX_ACCESS


def test_leading_blank_lines_do_not_consume_the_sample() -> None:
    lines = [""] * 400 + [JSON_LINE]

    assert detect_format(lines, DEFAULT_PARSERS) is DetectedFormat.JSON_LINES


def test_stack_trace_longer_than_the_sample_is_still_detected() -> None:
    trace = [f"    at o.e.Frame{index}.call(Frame.java:{index})" for index in range(400)]
    lines = [SPRING_LINE, "java.lang.IllegalStateException: boom", *trace]

    result = parse_log(lines, LogFormat.AUTO, DEFAULT_PARSERS)

    assert result.source_format is DetectedFormat.SPRING_BOOT
    assert [(e.line_start, e.line_end) for e in result.events] == [(1, len(lines))]
    assert result.events[0].exception_type == "java.lang.IllegalStateException"


def test_whole_file_is_parsed_after_detection() -> None:
    lines = [NGINX_LINE] * 300

    result = parse_log(lines, LogFormat.AUTO, DEFAULT_PARSERS)

    assert len(result.events) == len(lines)


# --- Otros bordes ---


def test_bom_is_ignored_for_detection() -> None:
    lines = split_lines("\ufeff" + PYTHON_LINE + "\n")

    assert detect_format(lines, DEFAULT_PARSERS) is DetectedFormat.PYTHON_LOGGING


@pytest.mark.parametrize("text", ["", "\n\n", "   \n\t\n"])
def test_blank_file_is_empty(text: str) -> None:
    with raises_code(ErrorCode.EMPTY_FILE):
        parse_log(split_lines(text), LogFormat.AUTO, DEFAULT_PARSERS)


def test_known_limitation_one_foreign_header_early_in_the_file_causes_ambiguity() -> None:
    # Documentado en ADR-011: continuación permisiva (RB-013) + cobertura >= 50 %.
    lines = [PYTHON_LINE, SPRING_LINE, *([PYTHON_LINE] * 8)]

    with raises_code(ErrorCode.AMBIGUOUS_LOG_FORMAT):
        detect_format(lines, DEFAULT_PARSERS)
    assert len(parse_log(lines, LogFormat.PYTHON_LOGGING, DEFAULT_PARSERS).events) == 9


def test_known_limitation_single_header_legitimizes_following_free_text() -> None:
    # ADR-011: un encabezado Spring convierte el texto libre posterior en continuación.
    lines = [SPRING_LINE, *load("unknown.txt")]

    result = parse_log(lines, LogFormat.AUTO, DEFAULT_PARSERS)

    assert result.source_format is DetectedFormat.SPRING_BOOT
    assert [(e.line_start, e.line_end) for e in result.events] == [(1, len(lines))]


# --- Propiedades de TEST_DATA_MATRIX con los parsers reales ---


@pytest.mark.parametrize("name", FIXTURE_FORMATS)
def test_blank_lines_never_create_events_nor_unparsed_lines(name: str) -> None:
    lines = load(name)
    parser = DEFAULT_PARSERS[FIXTURE_FORMATS[name]]
    base = parser.parse(lines)

    trailing = parser.parse([*lines, "", "  "])
    leading = parser.parse(["", *lines])

    assert (len(trailing.events), trailing.unparsed_lines) == (
        len(base.events),
        base.unparsed_lines,
    )
    assert trailing.blank_lines == base.blank_lines + 2
    assert [(e.line_start - 1, e.line_end - 1) for e in leading.events] == [
        (e.line_start, e.line_end) for e in base.events
    ]
