"""T13: estadisticas y calidad en memoria, sin extrapolacion, saneado ni E/S."""

from collections import Counter
from collections.abc import Sequence
from datetime import datetime
from uuid import UUID, uuid4

from app.domain.events import (
    ISSUE_SEVERITIES,
    DetectedFormat,
    NormalizedLogEvent,
    Severity,
    TemporalQuality,
)
from app.domain.snapshots import (
    AnalysisStatistics,
    AnalysisWarning,
    IssueGroup,
    SeverityCounts,
    Timeline,
    TimelinePoint,
    WarningCode,
)
from app.parsers.base import ParseResult

TIMELINE_BUCKET_MINUTES = 15
TOP_ERROR_ROUTE_LIMIT = 10


def _temporal_quality(events: Sequence[NormalizedLogEvent]) -> TemporalQuality:
    kinds = {event.has_zoned_timestamp for event in events if event.timestamp is not None}
    if not kinds:
        return TemporalQuality.NONE
    if len(kinds) > 1:
        return TemporalQuality.MIXED
    return TemporalQuality.ZONED if True in kinds else TemporalQuality.UNZONED


def _timeline(events: Sequence[NormalizedLogEvent], quality: TemporalQuality) -> Timeline | None:
    if quality not in {TemporalQuality.ZONED, TemporalQuality.UNZONED}:
        return None
    event_counts: Counter[datetime] = Counter()
    issue_counts: Counter[datetime] = Counter()
    for event in events:
        if event.timestamp is None:
            continue
        start = event.timestamp.replace(
            minute=event.timestamp.minute // TIMELINE_BUCKET_MINUTES * TIMELINE_BUCKET_MINUTES,
            second=0,
            microsecond=0,
        )
        event_counts[start] += 1
        if event.is_issue:
            issue_counts[start] += 1
    return Timeline(
        bucket_minutes=TIMELINE_BUCKET_MINUTES,
        timezone_mode="UTC" if quality == TemporalQuality.ZONED else "LOCAL",
        points=tuple(
            TimelinePoint(start=start, events=count, issues=issue_counts[start])
            for start, count in sorted(event_counts.items())
        ),
    )


def _error_route_key(event: NormalizedLogEvent) -> tuple[str, str, int] | None:
    status, method, path = event.http_status, event.http_method, event.http_path
    if status is None or status < 400 or method is None or path is None:
        return None
    if not method.strip() or not path.strip() or len(path) > 500:
        return None
    if "\x00" in method or "\x00" in path:
        return None
    try:
        method.encode("utf-8")
        path.encode("utf-8")
    except UnicodeEncodeError:
        return None
    return method, path, status


def _http_summary(events: Sequence[NormalizedLogEvent]) -> dict[str, object] | None:
    families: Counter[int] = Counter()
    routes: Counter[tuple[str, str, int]] = Counter()
    for event in events:
        if event.http_status is not None:
            families[event.http_status // 100] += 1
        key = _error_route_key(event)
        if key is not None:
            routes[key] += 1
    if not families:
        return None
    ranked = sorted(routes.items(), key=lambda item: (-item[1], item[0]))[:TOP_ERROR_ROUTE_LIMIT]
    return {
        "total_requests": sum(families.values()),
        "status_classes": {f"{family}xx": families[family] for family in range(1, 6)},
        "top_error_routes": tuple(
            {"method": key[0], "path": key[1], "status": key[2], "count": count}
            for key, count in ranked
        ),
    }


def build_statistics(result: ParseResult, groups: Sequence[IssueGroup]) -> AnalysisStatistics:
    """Cuenta todo lo reconocido; los grupos deben corresponder al mismo resultado."""
    if not result.events:
        raise ValueError("Se requiere al menos un evento reconocido")
    counts = Counter(event.level for event in result.events)
    if any(
        sum(group.occurrences for group in groups if group.severity == level) != counts[level]
        for level in ISSUE_SEVERITIES
    ):
        raise ValueError("Los grupos no cubren las incidencias reconocidas por nivel")
    if (
        len({group.id for group in groups}) != len(groups)
        or len({group.fingerprint for group in groups}) != len(groups)
        or len({group.analysis_id for group in groups}) > 1
    ):
        raise ValueError("Los grupos deben ser unicos y pertenecer al mismo analisis")
    quality = _temporal_quality(result.events)
    comparable = quality in {TemporalQuality.ZONED, TemporalQuality.UNZONED}
    timestamps = [event.timestamp for event in result.events if event.timestamp is not None]
    return AnalysisStatistics.model_validate(
        {
            "total_lines": result.total_lines,
            "total_events": len(result.events),
            "unparsed_lines": result.unparsed_lines,
            "issue_events": sum(counts[level] for level in ISSUE_SEVERITIES),
            "unique_issue_groups": len(groups),
            "severity_counts": SeverityCounts.model_validate(
                {level.value: counts[level] for level in Severity}
            ),
            "http_summary": _http_summary(result.events),
            "timeline": _timeline(result.events, quality),
            "temporal_quality": quality,
            "first_event_at": min(timestamps) if comparable else None,
            "last_event_at": max(timestamps) if comparable else None,
        }
    )


def build_quality_warnings(
    result: ParseResult, *, analysis_id: UUID, created_at: datetime
) -> tuple[AnalysisWarning, ...]:
    """Explica limitaciones con recuentos fisicos y mensajes sin contenido del log."""
    missing = unzoned = zoned = limited = 0
    for event in result.events:
        span = event.line_end - event.line_start + 1
        if event.timestamp is None:
            missing += span
        elif event.has_zoned_timestamp:
            zoned += span
        else:
            unzoned += span
        if event.level == Severity.UNKNOWN or (
            event.http_status is not None
            and event.http_status >= 400
            and _error_route_key(event) is None
        ):
            limited += span
    specifications: list[tuple[WarningCode, str, int]] = [
        (
            "GENERIC_LOG_FORMAT",
            "Formato de texto no reconocido: un registro por linea no vacia, sin inferir "
            "fechas ni niveles. Los registros UNKNOWN no permiten concluir que no haya errores.",
            len(result.events) if result.source_format is DetectedFormat.GENERIC else 0,
        ),
        (
            "UNPARSED_LINES",
            "Hay lineas no interpretadas; no se incluyen en los eventos reconocidos.",
            result.unparsed_lines,
        ),
        (
            "PARTIAL_TIMESTAMP_COVERAGE",
            "Hay eventos sin fecha; no se inventan instantes ni se incluyen en la serie temporal.",
            missing,
        ),
        (
            "UNZONED_TIMESTAMPS",
            "Hay fechas locales sin zona; se conserva su hora original sin asumir UTC.",
            unzoned,
        ),
        (
            "MIXED_TIMESTAMP_KINDS",
            "Se mezclan fechas con y sin zona; no se genera intervalo global ni serie temporal.",
            zoned + unzoned if zoned and unzoned else 0,
        ),
        (
            "LIMITED_FORMAT_SUPPORT",
            "Hay niveles UNKNOWN o rutas de error incompletas/no representables; "
            "solo se calculan metricas sustentadas.",
            limited,
        ),
    ]
    return tuple(
        AnalysisWarning(
            id=uuid4(),
            analysis_id=analysis_id,
            code=code,
            message=message,
            affected_lines=count,
            created_at=created_at,
        )
        for code, message, count in specifications
        if count
    )
