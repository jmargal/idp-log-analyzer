"""Parser NGINX_ACCESS (T08, ADR-010): `log_format combined` de Nginx.

Línea completa (fullmatch):
`$remote_addr - $remote_user [$time_local] "$request" $status $body_bytes_sent
"$http_referer" "$http_user_agent"`.
- Una línea válida = un evento (`line_start == line_end`); no hay multilínea.
- `time_local` = `dd/Mon/yyyy:HH:MM:SS ±HHMM`; mes inglés con mayúscula inicial resuelto con
  tabla propia (sin `strptime %b`, que depende del locale). Fecha u offset imposible (horas > 23
  o minutos > 59) -> línea no interpretada. Timestamp aware (el evento lo pasa a UTC).
- `status` = 3 dígitos en 100..599; si no -> línea no interpretada.
- `request` válida = `METHOD /target HTTP/x[.y]`; `http_path` = target sin `?…` ni `#…`.
  Cualquier otra (`-`, basura TLS, target absoluto, `CONNECT host:443`) -> evento con
  `http_method`/`http_path` = None y `message` = `<invalid-request> {status}`.
- Privacidad: IP, usuario remoto, referer, user-agent y query string nunca llegan al evento.
- No soportados: formato `common` (sin referer/user-agent), `log_format` personalizados y el
  error log de Nginx; esas líneas son no interpretadas.
"""

import re
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta, timezone

from app.domain.events import DetectedFormat, NormalizedLogEvent, severity_from_http_status
from app.parsers.base import ParseResult, build_parse_result

_LINE_RE = re.compile(
    r"\S+ - \S+ "
    r"\[(?P<day>\d{2})/(?P<month>[A-Za-z]{3})/(?P<year>\d{4})"
    r":(?P<hour>\d{2}):(?P<minute>\d{2}):(?P<second>\d{2})"
    r" (?P<sign>[+-])(?P<offset_hours>\d{2})(?P<offset_minutes>\d{2})\]"
    r' "(?P<request>[^"]*)" (?P<status>\d{3}) (?:\d+|-) "[^"]*" "[^"]*"',
    re.ASCII,
)
_REQUEST_RE = re.compile(r"(?P<method>[A-Z]+) (?P<target>/\S*) HTTP/\d(?:\.\d)?", re.ASCII)
_PATH_END_RE = re.compile(r"[?#]")
_MONTHS: dict[str, int] = {
    name: number
    for number, name in enumerate(
        ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"),
        start=1,
    )
}
_INVALID_REQUEST = "<invalid-request>"


def _parse_timestamp(match: re.Match[str]) -> datetime | None:
    month = _MONTHS.get(match["month"])
    offset_hours = int(match["offset_hours"])
    offset_minutes = int(match["offset_minutes"])
    if month is None or offset_hours > 23 or offset_minutes > 59:
        return None
    delta = timedelta(hours=offset_hours, minutes=offset_minutes)
    try:
        timestamp = datetime(
            int(match["year"]),
            month,
            int(match["day"]),
            int(match["hour"]),
            int(match["minute"]),
            int(match["second"]),
            tzinfo=timezone(-delta if match["sign"] == "-" else delta),
        )
        # El evento convierte a UTC; en los extremos del calendario eso desborda (T10).
        timestamp.astimezone(UTC)
    except (ValueError, OverflowError):
        return None
    return timestamp


def _parse_line(line: str, number: int) -> NormalizedLogEvent | None:
    match = _LINE_RE.fullmatch(line)
    if match is None:
        return None
    status = int(match["status"])
    if not 100 <= status <= 599:
        return None
    timestamp = _parse_timestamp(match)
    if timestamp is None:
        return None

    method: str | None = None
    path: str | None = None
    request = _REQUEST_RE.fullmatch(match["request"])
    if request is not None:
        method = request["method"]
        path = _PATH_END_RE.split(request["target"], maxsplit=1)[0]
    message = f"{method} {path} {status}" if method else f"{_INVALID_REQUEST} {status}"

    return NormalizedLogEvent(
        timestamp=timestamp,
        level=severity_from_http_status(status),
        source_format=DetectedFormat.NGINX_ACCESS,
        message=message,
        line_start=number,
        line_end=number,
        http_status=status,
        http_method=method,
        http_path=path,
    )


class NginxAccessParser:
    source_format: DetectedFormat = DetectedFormat.NGINX_ACCESS

    def parse(self, lines: Sequence[str]) -> ParseResult:
        events = [
            event
            for number, line in enumerate(lines, start=1)
            if (event := _parse_line(line, number)) is not None
        ]
        return build_parse_result(self.source_format, lines, events)
