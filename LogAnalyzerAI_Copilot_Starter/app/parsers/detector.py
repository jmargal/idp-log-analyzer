"""Seleccion de parser: formato explicito o deteccion AUTO (ADR-037).

AUTO analiza el archivo completo, acotado por ingestion, sin penalizar el preambulo.
Cada perfil especifico exige eventos y cobertura >= MIN_DETECTION_COVERAGE desde
su primer evento. Ninguno plausible -> GENERIC si esta registrado; varios -> ambiguo.
Formato explicito: solo ese parser; cero eventos -> FORMAT_MISMATCH.
"""

from collections.abc import Mapping, Sequence

from app.core.errors import AppError, ErrorCode
from app.domain.events import DetectedFormat, LogFormat
from app.parsers.base import LogParser, ParseResult, is_blank

MIN_DETECTION_COVERAGE = 0.5


def detection_sample(lines: Sequence[str]) -> Sequence[str]:
    first = next((index for index, line in enumerate(lines) if not is_blank(line)), None)
    if first is None:
        return []
    return lines[first:]


def coverage(result: ParseResult, lines: Sequence[str]) -> float:
    if not result.events:
        return 0.0
    non_blank = sum(1 for line in lines if not is_blank(line))
    preamble = sum(1 for line in lines[: result.events[0].line_start - 1] if not is_blank(line))
    considered = non_blank - preamble
    if considered == 0:
        return 0.0
    return (non_blank - result.unparsed_lines) / considered


def detect_format(
    lines: Sequence[str], parsers: Mapping[DetectedFormat, LogParser]
) -> DetectedFormat:
    sample = detection_sample(lines)
    if not sample:
        raise AppError(ErrorCode.EMPTY_FILE)

    plausible: list[DetectedFormat] = []
    for source_format in DetectedFormat:
        if source_format is DetectedFormat.GENERIC:
            continue
        parser = parsers.get(source_format)
        if parser is None:
            continue
        result = _run_parser(parser, source_format, sample)
        if result.events and coverage(result, sample) >= MIN_DETECTION_COVERAGE:
            plausible.append(source_format)

    if not plausible:
        if DetectedFormat.GENERIC in parsers:
            return DetectedFormat.GENERIC
        raise AppError(
            ErrorCode.UNSUPPORTED_LOG_FORMAT,
            details={"supported_formats": [fmt.value for fmt in DetectedFormat]},
        )
    if len(plausible) > 1:
        raise AppError(
            ErrorCode.AMBIGUOUS_LOG_FORMAT,
            details={"candidate_formats": [fmt.value for fmt in plausible]},
        )
    return plausible[0]


def parse_log(
    lines: Sequence[str],
    requested: LogFormat,
    parsers: Mapping[DetectedFormat, LogParser],
) -> ParseResult:
    """Devuelve el resultado completo del parser elegido o lanza el `AppError` del contrato."""
    explicit = requested is not LogFormat.AUTO
    source_format = DetectedFormat(requested.value) if explicit else detect_format(lines, parsers)
    result = _run_parser(parsers[source_format], source_format, lines)
    if not result.events:
        # Con AUTO no debería ocurrir (la muestra ya tenía eventos); se mantiene como salvaguarda.
        raise AppError(ErrorCode.FORMAT_MISMATCH if explicit else ErrorCode.NO_VALID_EVENTS)
    return result


def _run_parser(
    parser: LogParser, source_format: DetectedFormat, lines: Sequence[str]
) -> ParseResult:
    if parser.source_format is not source_format:
        raise ValueError(f"Registro inconsistente: {source_format} -> {parser.source_format}")
    result = parser.parse(lines)
    if result.source_format is not source_format or result.total_lines != len(lines):
        raise ValueError(f"El parser {source_format} incumple el contrato ParseResult")
    return result
