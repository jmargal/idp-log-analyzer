"""Parser SPRING_BOOT: logback de Spring Boot 2.x/3.x y cabecera Java personalizada.

Encabezado: `TIMESTAMP LEVEL PID --- [app]? [thread] logger : mensaje`.
- TIMESTAMP `YYYY-MM-DD[T ]HH:MM:SS[.,]mmm` con offset opcional (`Z`, `±HH:MM`, `±HHMM`):
  con offset -> aware (el evento lo pasa a UTC); sin offset -> naive, nunca se asume UTC.
- Alternativo: `DD MMM YYYY HH:MM:SS,mmm [thread] LEVEL logger:linea - mensaje`;
    meses ingleses independientes del locale, sin zona horaria ni servicio inferidos.
- Fecha/hora imposible -> la línea no es encabezado.
- Continuación (RB-013): líneas no vacías no encabezado tras un encabezado; antes del primer
  encabezado son no interpretadas (las contabiliza `build_parse_result`).
- `exception_type`: primera línea de continuación con forma `paquete.Clase[: texto]`.
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta, timezone, tzinfo

from app.domain.events import (
    EMPTY_MESSAGE_PLACEHOLDER,
    DetectedFormat,
    NormalizedLogEvent,
    Severity,
    normalize_severity,
)
from app.parsers.base import ParseResult, build_parse_result, is_blank

_HEADER_RE = re.compile(
    r"(?P<year>\d{4})-(?P<month>\d{2})-(?P<day>\d{2})[T ]"
    r"(?P<hour>\d{2}):(?P<minute>\d{2}):(?P<second>\d{2})[.,](?P<millis>\d{3})"
    r"(?P<offset>Z|[+-]\d{2}:?\d{2})?"
    r" +(?P<level>TRACE|DEBUG|INFO|WARN|ERROR|FATAL)"
    r" +\d+ +---"
    r" +(?:\[(?P<app>[^\]]*)\] *)?\[[^\]]*\]"
    r" +(?P<logger>\S+) +: ?(?P<message>.*)",
    re.ASCII,
)
_CUSTOM_HEADER_RE = re.compile(
    r"(?P<day>\d{1,2}) +(?P<month>[A-Za-z]{3}) +(?P<year>\d{4}) "
    r"(?P<hour>\d{2}):(?P<minute>\d{2}):(?P<second>\d{2}),(?P<millis>\d{3})"
    r" +\[[^\]]*\] +(?P<level>TRACE|DEBUG|INFO|WARN|ERROR|FATAL)"
    r" +(?P<logger>\S+):\d+ +- ?(?P<message>.*)",
    re.ASCII,
)
_MONTH_NAMES = (
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "May",
    "Jun",
    "Jul",
    "Aug",
    "Sep",
    "Oct",
    "Nov",
    "Dec",
)
_OFFSET_RE = re.compile(r"(?P<sign>[+-])(?P<hours>\d{2}):?(?P<minutes>\d{2})", re.ASCII)
# El último segmento debe empezar por mayúscula (Clase): evita `server.port: 8080` (QA T10).
_EXCEPTION_RE = re.compile(r"(?P<name>(?:[A-Za-z_$][\w$]*\.)+[A-Z][\w$]*)(?::.*)?")


@dataclass(frozen=True, slots=True)
class _Header:
    timestamp: datetime
    level: Severity
    service: str | None
    logger: str
    message: str


def _parse_offset(raw: str | None) -> tzinfo | None:
    """`None` sin offset; lanza `ValueError` si el offset es imposible."""
    if raw is None:
        return None
    if raw == "Z":
        return UTC
    match = _OFFSET_RE.fullmatch(raw)
    if match is None or int(match["minutes"]) > 59:
        raise ValueError(f"Offset inválido: {raw}")
    delta = timedelta(hours=int(match["hours"]), minutes=int(match["minutes"]))
    return timezone(-delta if match["sign"] == "-" else delta)


def _parse_header(line: str) -> _Header | None:
    match = _HEADER_RE.fullmatch(line) or _CUSTOM_HEADER_RE.fullmatch(line)
    if match is None:
        return None
    try:
        month = match["month"]
        timestamp = datetime(
            int(match["year"]),
            int(month) if month.isdigit() else _MONTH_NAMES.index(month) + 1,
            int(match["day"]),
            int(match["hour"]),
            int(match["minute"]),
            int(match["second"]),
            int(match["millis"]) * 1000,
            tzinfo=_parse_offset(match.groupdict().get("offset")),
        )
        if timestamp.tzinfo is not None:
            # El evento convierte a UTC; en los extremos del calendario eso desborda (T10).
            timestamp.astimezone(UTC)
    except (ValueError, OverflowError):
        return None
    app = (match.groupdict().get("app") or "").strip()
    return _Header(
        timestamp=timestamp,
        level=normalize_severity(match["level"]),
        service=app or None,
        logger=match["logger"],
        message=match["message"].rstrip() or EMPTY_MESSAGE_PLACEHOLDER,
    )


def _exception_type(line: str) -> str | None:
    match = _EXCEPTION_RE.fullmatch(line.strip())
    return match["name"] if match else None


def _build_event(
    header: _Header, line_start: int, line_end: int, exception_type: str | None
) -> NormalizedLogEvent:
    return NormalizedLogEvent(
        timestamp=header.timestamp,
        level=header.level,
        source_format=DetectedFormat.SPRING_BOOT,
        message=header.message,
        line_start=line_start,
        line_end=line_end,
        service=header.service,
        logger=header.logger,
        exception_type=exception_type,
    )


class SpringBootParser:
    source_format: DetectedFormat = DetectedFormat.SPRING_BOOT

    def parse(self, lines: Sequence[str]) -> ParseResult:
        events: list[NormalizedLogEvent] = []
        current: _Header | None = None
        start = end = 0
        exception_type: str | None = None

        for number, line in enumerate(lines, start=1):
            header = _parse_header(line)
            if header is not None:
                if current is not None:
                    events.append(_build_event(current, start, end, exception_type))
                current, start, end, exception_type = header, number, number, None
            elif current is not None and not is_blank(line):
                end = number
                if exception_type is None:
                    exception_type = _exception_type(line)

        if current is not None:
            events.append(_build_event(current, start, end, exception_type))
        return build_parse_result(self.source_format, lines, events)
