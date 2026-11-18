"""Parser JSON_LINES (T09, ADR-010, RB-022): un objeto JSON independiente por línea.

- Una línea válida = un evento (`line_start == line_end`); no hay multilínea: un objeto
  pretty-printed repartido en varias líneas no es JSON Lines y sus líneas quedan no interpretadas.
- `json.loads` que lanza `ValueError` (incluye `JSONDecodeError` y enteros gigantes) o
  `RecursionError` (anidamiento profundo), o resultado que no es `dict` -> línea no interpretada.
- Alias: manda la PRIMERA clave que EXISTA (`message`>`msg`, `level`>`severity`,
  `timestamp`>`time`), aunque su valor sea inválido; no se recurre al alias siguiente. Así el
  resultado depende solo de qué claves trae la línea, no de qué valor "funciona".
- `message`: obligatorio y `str`; vacío/solo espacios -> `EMPTY_MESSAGE_PLACEHOLDER`; ausente,
  `null` o no `str` -> línea no interpretada. Se conserva tal cual (sin interpretar ni recortar).
- `level`: `str` -> `normalize_severity`; ausente o no `str` -> `UNKNOWN`.
- `timestamp`: `str` ISO 8601 vía `datetime.fromisoformat`; con zona -> aware (el evento lo pasa
  a UTC), sin zona -> naive (nunca se asume UTC). Inválido, no `str` (epoch numérico), ausente,
  solo fecha (`2026-10-28`: no es un instante, aceptarlo inventaría la hora 00:00) o fuera de
  rango al convertir a UTC -> `None`; el evento sigue siendo válido (RB-020).
- Opcionales `logger`, `service`, `exception_type`: solo `str` no vacía (ni solo espacios).
- Campos HTTP nunca se extraen en el MVP. Claves no listadas se descartan; el objeto JSON no se
  conserva. Con claves duplicadas manda la última (comportamiento estándar de `json.loads`).
"""

import json
from collections.abc import Mapping, Sequence
from datetime import UTC, date, datetime

from app.domain.events import (
    EMPTY_MESSAGE_PLACEHOLDER,
    DetectedFormat,
    NormalizedLogEvent,
    Severity,
    normalize_severity,
)
from app.parsers.base import ParseResult, build_parse_result, is_blank

_MESSAGE_KEYS = ("message", "msg")
_LEVEL_KEYS = ("level", "severity")
_TIMESTAMP_KEYS = ("timestamp", "time")


def _first_present(payload: Mapping[str, object], keys: tuple[str, ...]) -> object:
    """Valor de la primera clave existente; `None` si no existe ninguna (equivale a `null`)."""
    for key in keys:
        if key in payload:
            return payload[key]
    return None


def _optional_text(value: object) -> str | None:
    return value.strip() or None if isinstance(value, str) else None


def _is_date_only(value: str) -> bool:
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _parse_timestamp(value: object) -> datetime | None:
    if not isinstance(value, str) or _is_date_only(value):
        return None
    try:
        parsed = datetime.fromisoformat(value)
        if parsed.tzinfo is not None:
            # Fechas extremas con offset (año 1 o 9999) desbordan al pasar a UTC en el evento.
            parsed.astimezone(UTC)
    except (ValueError, OverflowError):
        return None
    return parsed


def _parse_line(line: str, number: int) -> NormalizedLogEvent | None:
    if is_blank(line):
        return None
    try:
        payload: object = json.loads(line)
    except (ValueError, RecursionError):
        return None
    if not isinstance(payload, dict):
        return None

    message = _first_present(payload, _MESSAGE_KEYS)
    if not isinstance(message, str):
        return None
    raw_level = _first_present(payload, _LEVEL_KEYS)

    return NormalizedLogEvent(
        timestamp=_parse_timestamp(_first_present(payload, _TIMESTAMP_KEYS)),
        level=normalize_severity(raw_level) if isinstance(raw_level, str) else Severity.UNKNOWN,
        source_format=DetectedFormat.JSON_LINES,
        message=message if message.strip() else EMPTY_MESSAGE_PLACEHOLDER,
        line_start=number,
        line_end=number,
        service=_optional_text(payload.get("service")),
        logger=_optional_text(payload.get("logger")),
        exception_type=_optional_text(payload.get("exception_type")),
    )


class JsonLinesParser:
    source_format: DetectedFormat = DetectedFormat.JSON_LINES

    def parse(self, lines: Sequence[str]) -> ParseResult:
        events = [
            event
            for number, line in enumerate(lines, start=1)
            if (event := _parse_line(line, number)) is not None
        ]
        return build_parse_result(self.source_format, lines, events)
