"""Parser PYTHON_LOGGING (T07, ADR-005/ADR-010).

Único `Formatter` soportado: `%(asctime)s - %(name)s - %(levelname)s - %(message)s`.

Encabezado (línea completa): `YYYY-MM-DD HH:MM:SS,mmm - logger - LEVEL - mensaje`.
- Fecha con espacio, coma y 3 dígitos de milisegundos; sin zona -> timestamp naive siempre.
- `logger` = segmento no vacío hasta el primer ` - ` (no puede contener ` - `).
- `LEVEL` = `[A-Z]+` normalizado con `normalize_severity` (desconocido -> UNKNOWN).
- Mensaje vacío (`LEVEL - ` o `LEVEL -`) -> `EMPTY_MESSAGE_PLACEHOLDER`.
- Fecha/hora imposible -> la línea no es encabezado.
- Continuación (RB-013): líneas no vacías no encabezado tras un encabezado; antes del primer
  encabezado son no interpretadas (las contabiliza `build_parse_result`).
- `exception_type`: solo si alguna continuación es `Traceback (most recent call last):`; es la
  última línea no indentada con forma `Nombre[: texto]` o `mod.Nombre[: texto]` posterior al
  último `Traceback`, de modo que en cadenas `During handling...` gana la excepción final.
  Limitación: una línea suelta no indentada de una sola palabra (p. ej. `Retrying`) escrita tras
  el traceback se tomaría como excepción.
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

from app.domain.events import (
    EMPTY_MESSAGE_PLACEHOLDER,
    DetectedFormat,
    NormalizedLogEvent,
    Severity,
    normalize_severity,
)
from app.parsers.base import ParseResult, build_parse_result, is_blank

_HEADER_RE = re.compile(
    r"(?P<year>\d{4})-(?P<month>\d{2})-(?P<day>\d{2}) "
    r"(?P<hour>\d{2}):(?P<minute>\d{2}):(?P<second>\d{2}),(?P<millis>\d{3})"
    r" - (?P<logger>\S(?:(?:(?! - ).)*\S)?)"
    r" - (?P<level>[A-Z]+)"
    r" -(?: (?P<message>.*))?",
    re.ASCII,
)
_TRACEBACK_MARKER = "Traceback (most recent call last):"
_EXCEPTION_RE = re.compile(r"(?P<name>[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*)(?::.*)?")


@dataclass(frozen=True, slots=True)
class _Header:
    timestamp: datetime
    level: Severity
    logger: str
    message: str


def _parse_header(line: str) -> _Header | None:
    match = _HEADER_RE.fullmatch(line)
    if match is None:
        return None
    try:
        timestamp = datetime(
            int(match["year"]),
            int(match["month"]),
            int(match["day"]),
            int(match["hour"]),
            int(match["minute"]),
            int(match["second"]),
            int(match["millis"]) * 1000,
        )
    except ValueError:
        return None
    return _Header(
        timestamp=timestamp,
        level=normalize_severity(match["level"]),
        logger=match["logger"],
        message=(match["message"] or "").rstrip() or EMPTY_MESSAGE_PLACEHOLDER,
    )


def _exception_type(line: str) -> str | None:
    if line.startswith((" ", "\t")):
        return None
    match = _EXCEPTION_RE.fullmatch(line.rstrip())
    return match["name"] if match else None


def _build_event(
    header: _Header, line_start: int, line_end: int, exception_type: str | None
) -> NormalizedLogEvent:
    return NormalizedLogEvent(
        timestamp=header.timestamp,
        level=header.level,
        source_format=DetectedFormat.PYTHON_LOGGING,
        message=header.message,
        line_start=line_start,
        line_end=line_end,
        logger=header.logger,
        exception_type=exception_type,
    )


class PythonLoggingParser:
    source_format: DetectedFormat = DetectedFormat.PYTHON_LOGGING

    def parse(self, lines: Sequence[str]) -> ParseResult:
        events: list[NormalizedLogEvent] = []
        current: _Header | None = None
        start = end = 0
        in_traceback = False
        exception_type: str | None = None

        for number, line in enumerate(lines, start=1):
            header = _parse_header(line)
            if header is not None:
                if current is not None:
                    events.append(_build_event(current, start, end, exception_type))
                current, start, end = header, number, number
                in_traceback, exception_type = False, None
            elif current is not None and not is_blank(line):
                end = number
                if line.strip() == _TRACEBACK_MARKER:
                    # Solo cuentan las excepciones posteriores al último traceback.
                    in_traceback, exception_type = True, None
                elif in_traceback:
                    exception_type = _exception_type(line) or exception_type

        if current is not None:
            events.append(_build_event(current, start, end, exception_type))
        return build_parse_result(self.source_format, lines, events)
