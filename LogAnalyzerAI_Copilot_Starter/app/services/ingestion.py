"""T18: archivos acotados hasta un agregado saneado y un unico guardado atomico."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import PureWindowsPath
from uuid import UUID, uuid4

from app.core.config import CONTRACT_CONTEXT_MAX_BYTES, CONTRACT_LOG_MAX_BYTES
from app.core.errors import AppError, ErrorCode
from app.domain.events import DetectedFormat, NormalizedLogEvent
from app.domain.groups import GroupFingerprint
from app.domain.persistence import PersistenceError, PersistenceGateway
from app.domain.snapshots import AnalysisSnapshot, AnalysisWarning, IssueGroup, IssueSample
from app.parsers.base import split_lines
from app.parsers.detector import parse_log
from app.parsers.registry import DEFAULT_PARSERS
from app.security.sanitization import sanitize_context, sanitize_text
from app.security.upload_validation import validate_inputs
from app.services.grouping import build_issue_key, group_issues, normalize_message
from app.services.statistics import build_quality_warnings, build_statistics

PARSER_VERSION = "1.1.0"


def _utc_now() -> datetime:
    return datetime.now(UTC)


@dataclass(slots=True)
class _Sanitizer:
    redacted: bool = False
    truncated: bool = False

    def text(self, value: str, limit: int | None = None) -> str:
        result = sanitize_text(value, max_chars=limit)
        self.redacted |= result.redaction_count > 0
        self.truncated |= result.truncated
        return result.text

    def optional(self, value: str | None, limit: int | None = None) -> str | None:
        return None if value is None else self.text(value, limit)

    def filename(self, value: str) -> str:
        suffix = PureWindowsPath(value).suffix
        return self.text(value[: -len(suffix)], 255 - len(suffix)) + suffix


def _safe_groups(
    groups: tuple[IssueGroup, ...],
    events: tuple[NormalizedLogEvent, ...],
    lines: Sequence[str],
    sanitizer: _Sanitizer,
) -> tuple[IssueGroup, ...]:
    representatives: dict[str, list[NormalizedLogEvent]] = {}
    for event in events:
        if event.is_issue:
            fingerprint = GroupFingerprint.from_key(build_issue_key(event)).value
            members = representatives.setdefault(fingerprint, [])
            if len(members) < 3:
                members.append(event)
    sanitized = []
    for group in groups:
        members = representatives[group.fingerprint.value]
        first = members[0]
        key = build_issue_key(first)
        samples = []
        for order, event in enumerate(members, start=1):
            excerpt = event.message
            if event.source_format is not DetectedFormat.JSON_LINES:
                continuation = lines[event.line_start : event.line_end]
                if continuation:
                    excerpt += "\n" + "\n".join(continuation)
            samples.append(
                IssueSample(
                    id=uuid4(),
                    issue_group_id=group.id,
                    sample_order=order,
                    line_start=event.line_start,
                    line_end=event.line_end,
                    sanitized_excerpt=sanitizer.text(excerpt, 1200),
                    occurred_at=event.timestamp,
                )
            )
        payload = group.model_dump()
        payload.update(
            fingerprint=group.fingerprint,
            normalized_message=sanitizer.text(
                normalize_message(sanitizer.text(first.message)), 1000
            ),
            exception_type=sanitizer.optional(first.exception_type, 200),
            logger=sanitizer.optional(first.logger, 255),
            http_method=sanitizer.optional(first.http_method),
            http_path=sanitizer.optional(key.http_path, 500),
            samples=tuple(samples),
        )
        sanitized.append(IssueGroup.model_validate(payload))
    return tuple(sanitized)


def _warning(code: str, message: str, analysis_id: UUID, created_at: datetime) -> AnalysisWarning:
    return AnalysisWarning.model_validate(
        {
            "id": uuid4(),
            "analysis_id": analysis_id,
            "code": code,
            "message": message,
            "created_at": created_at,
        }
    )


def ingest_log(
    log_file: tuple[str, bytes] | None,
    *,
    gateway: PersistenceGateway,
    context_file: tuple[str, bytes] | None = None,
    application: str | None = None,
    requested_format: str | None = None,
    log_max_bytes: int = CONTRACT_LOG_MAX_BYTES,
    context_max_bytes: int = CONTRACT_CONTEXT_MAX_BYTES,
) -> AnalysisSnapshot:
    """Procesa bytes ya acotados por el adaptador; devuelve C4 solo tras guardar.

    El propietario de un stream debe usar read_limited y cerrar sus temporales.
    No recibe proveedores IA, rutas de escritura ni DTOs de preview/HTTP.
    """
    try:
        snapshot = _prepare_snapshot(
            log_file,
            context_file,
            application=application,
            requested_format=requested_format,
            log_max_bytes=log_max_bytes,
            context_max_bytes=context_max_bytes,
        )
    except AppError as error:
        raise error from None
    except ValueError:
        raise AppError(ErrorCode.INTERNAL_ERROR) from None
    try:
        gateway.save(snapshot)
    except PersistenceError:
        raise AppError(ErrorCode.PERSISTENCE_ERROR) from None
    return snapshot


def _prepare_snapshot(
    log_file: tuple[str, bytes] | None,
    context_file: tuple[str, bytes] | None,
    *,
    application: str | None,
    requested_format: str | None,
    log_max_bytes: int,
    context_max_bytes: int,
) -> AnalysisSnapshot:
    validated = validate_inputs(
        log_file,
        context_file,
        application=application,
        requested_format=requested_format,
        log_max_bytes=log_max_bytes,
        context_max_bytes=context_max_bytes,
    )
    analysis_id, created_at = uuid4(), _utc_now()
    lines = split_lines(validated.log_file.text)
    result = parse_log(lines, validated.requested_format, DEFAULT_PARSERS)
    groups = group_issues(result.events, analysis_id=analysis_id, created_at=created_at)
    statistics = build_statistics(result, groups)
    sanitizer = _Sanitizer()
    safe_groups = _safe_groups(groups, result.events, lines, sanitizer)
    stats_payload = statistics.model_dump(by_alias=True)
    if statistics.http_summary is not None:
        routes: dict[tuple[str, str, int], int] = {}
        for route in statistics.http_summary.top_error_routes:
            route_key = (
                sanitizer.text(route.method),
                sanitizer.text(route.path, 500),
                route.status,
            )
            routes[route_key] = routes.get(route_key, 0) + route.count
        stats_payload["http_summary"]["top_error_routes"] = tuple(
            {"method": method, "path": path, "status": status, "count": count}
            for (method, path, status), count in sorted(
                routes.items(), key=lambda item: (-item[1], item[0])
            )
        )
    context = sanitize_context(
        validated.context_file, analysis_id=analysis_id, created_at=created_at
    )
    if validated.context_file is not None:
        sanitizer.text(validated.context_file.text)
        sanitizer.filename(validated.context_file.filename)
    safe_filename = sanitizer.filename(validated.log_file.filename)
    safe_application = sanitizer.optional(validated.application, 120)
    warnings = list(build_quality_warnings(result, analysis_id=analysis_id, created_at=created_at))
    if sanitizer.redacted:
        warnings.append(
            _warning(
                "REDACTION_APPLIED",
                "Se han ocultado patrones sensibles conocidos.",
                analysis_id,
                created_at,
            )
        )
    if sanitizer.truncated:
        warnings.append(
            _warning(
                "TRUNCATED_SAMPLE",
                "Se han recortado textos de presentacion persistidos.",
                analysis_id,
                created_at,
            )
        )
    return AnalysisSnapshot.model_validate(
        {
            "metadata": {
                "id": analysis_id,
                "application_name": safe_application,
                "original_filename": safe_filename,
                "original_sha256": validated.log_file.original_sha256,
                "file_size_bytes": validated.log_file.size_bytes,
                "requested_format": validated.requested_format,
                "detected_format": result.source_format,
                "processing_status": "COMPLETED_WITH_WARNINGS"
                if any(warning.code != "REDACTION_APPLIED" for warning in warnings)
                else "COMPLETED",
                "parser_version": PARSER_VERSION,
                "created_at": created_at,
                "completed_at": _utc_now(),
            },
            "statistics": stats_payload,
            "groups": safe_groups,
            "context": context,
            "warnings": tuple(warnings),
        }
    )
