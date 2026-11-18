"""T12: agrupacion conservadora en memoria; no sanea secretos ni guarda eventos."""

import re
from collections.abc import Sequence
from datetime import datetime
from uuid import UUID, uuid4

from app.domain.events import NormalizedLogEvent
from app.domain.groups import FingerprintKey, GroupFingerprint
from app.domain.snapshots import IssueGroup

DEFAULT_VARIABLE_FIELDS = frozenset({"pedidoId"})
TRUNCATION_MARKER = "...[truncado]"
_UUID_TEXT = r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}"
_UUID_PATTERN = re.compile(rf"(?<![\w-]){_UUID_TEXT}(?![\w-])")
_UUID_SEGMENT = re.compile(_UUID_TEXT)
_SPECIAL_CHARACTERS = re.compile(r"\\|\x00|[\ud800-\udfff]")


def _visible_character(match: re.Match[str]) -> str:
    character = match.group()
    if character == "\\":
        return "\\\\"
    if character == "\x00":
        return r"\0"
    return f"\\u{ord(character):04x}"


def _visible_text(text: str) -> str:
    return _SPECIAL_CHARACTERS.sub(_visible_character, text)


def _variable_pattern(fields: frozenset[str]) -> re.Pattern[str] | None:
    if any(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", field) is None for field in fields):
        raise ValueError("Los campos variables deben ser identificadores explicitos validos")
    if not fields:
        return None
    names = "|".join(re.escape(field) for field in sorted(fields))
    return re.compile(
        rf"(?<![\w.-])(?P<field>{names})(?P<separator>[ \t]*=[ \t]*)"
        r"[A-Za-z0-9][A-Za-z0-9_-]*(?![\w.-])"
    )


def normalize_message(
    message: str, *, variable_fields: frozenset[str] = DEFAULT_VARIABLE_FIELDS
) -> str:
    """Sustituye UUID y campos declarados; preserva otros numeros, espacios y textos."""
    pattern = _variable_pattern(variable_fields)
    normalized = _visible_text(message)
    if pattern is not None:
        normalized = pattern.sub(
            lambda match: f"{match['field']}{match['separator']}<ID>", normalized
        )
    return _UUID_PATTERN.sub("<UUID>", normalized)


def _normalized_path(path: str) -> str:
    return "/".join(
        "<UUID>" if _UUID_SEGMENT.fullmatch(segment) else _visible_text(segment)
        for segment in path.split("/")
    )


def _fingerprint_key(event: NormalizedLogEvent, variable_fields: frozenset[str]) -> FingerprintKey:
    return FingerprintKey(
        detected_format=event.source_format,
        severity=event.level,
        normalized_message=normalize_message(event.message, variable_fields=variable_fields),
        exception_type=None
        if event.exception_type is None
        else _visible_text(event.exception_type),
        logger=None if event.logger is None else _visible_text(event.logger),
        http_method=None if event.http_method is None else _visible_text(event.http_method),
        http_path=None if event.http_path is None else _normalized_path(event.http_path),
        http_status=event.http_status,
    )


def _present(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return text[: limit - len(TRUNCATION_MARKER)] + TRUNCATION_MARKER


def _build_group(
    key: FingerprintKey,
    events: Sequence[NormalizedLogEvent],
    *,
    analysis_id: UUID,
    created_at: datetime,
    comparable: bool,
) -> IssueGroup:
    timestamps = [event.timestamp for event in events if event.timestamp is not None]
    complete_time_range = comparable and len(timestamps) == len(events)
    return IssueGroup(
        id=uuid4(),
        analysis_id=analysis_id,
        fingerprint=GroupFingerprint.from_key(key),
        severity=key.severity,
        normalized_message=_present(key.normalized_message, 1000),
        exception_type=None if key.exception_type is None else _present(key.exception_type, 200),
        logger=None if key.logger is None else _present(key.logger, 255),
        http_method=key.http_method,
        http_path=None if key.http_path is None else _present(key.http_path, 500),
        http_status=key.http_status,
        occurrences=len(events),
        first_seen=min(timestamps) if complete_time_range else None,
        last_seen=max(timestamps) if complete_time_range else None,
        created_at=created_at,
    )


def build_issue_key(
    event: NormalizedLogEvent, *, variable_fields: frozenset[str] = DEFAULT_VARIABLE_FIELDS
) -> FingerprintKey:
    """Comparte la clave canonica con los consumidores de evidencias transitorias."""
    _variable_pattern(variable_fields)
    return _fingerprint_key(event, variable_fields)


def group_issues(
    events: Sequence[NormalizedLogEvent],
    *,
    analysis_id: UUID,
    created_at: datetime,
    variable_fields: frozenset[str] = DEFAULT_VARIABLE_FIELDS,
) -> tuple[IssueGroup, ...]:
    """Agrupa por primera aparicion; el uso persistente requiere entradas depuradas por T15."""
    _variable_pattern(variable_fields)
    timestamp_kinds = {event.has_zoned_timestamp for event in events if event.timestamp is not None}
    buckets: dict[FingerprintKey, list[NormalizedLogEvent]] = {}
    for event in events:
        if event.is_issue:
            key = _fingerprint_key(event, variable_fields)
            buckets.setdefault(key, []).append(event)
    return tuple(
        _build_group(
            key,
            members,
            analysis_id=analysis_id,
            created_at=created_at,
            comparable=len(timestamp_kinds) == 1,
        )
        for key, members in buckets.items()
    )
