"""Analisis transitorio de un log, sin persistencia ni IA."""

from collections.abc import Sequence
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from uuid import uuid4

from app.core.config import CONTRACT_CONTEXT_MAX_BYTES
from app.domain.events import DetectedFormat, LogFormat, NormalizedLogEvent, Severity
from app.domain.groups import GroupFingerprint
from app.domain.snapshots import IssueGroup
from app.parsers.base import split_lines
from app.parsers.detector import parse_log
from app.parsers.registry import DEFAULT_PARSERS
from app.schemas.preview import (
    PreviewContext,
    PreviewIssueGroup,
    PreviewResponse,
    PreviewSample,
    PreviewSanitization,
    PreviewWarning,
)
from app.security.sanitization import (
    SANITIZER_VERSION,
    SanitizationResult,
    sanitize_context,
    sanitize_text,
)
from app.security.upload_validation import validate_inputs
from app.services.grouping import build_issue_key, group_issues, normalize_message
from app.services.statistics import build_quality_warnings, build_statistics

PREVIEW_EVENT_LIMIT = 200


@dataclass(slots=True)
class _OutputSanitizer:
    redaction_count: int = 0
    truncated_texts: int = 0

    def apply(self, text: str, max_chars: int | None = None) -> SanitizationResult:
        result = sanitize_text(text, max_chars=max_chars)
        self.redaction_count += result.redaction_count
        self.truncated_texts += int(result.truncated)
        return result

    def text(self, text: str, max_chars: int | None = None) -> str:
        return self.apply(text, max_chars).text

    def optional(self, text: str | None, max_chars: int | None = None) -> str | None:
        return None if text is None else self.text(text, max_chars)


def _safe_event(event: NormalizedLogEvent, sanitizer: _OutputSanitizer) -> NormalizedLogEvent:
    return replace(
        event,
        message=sanitizer.text(event.message, 1200),
        service=sanitizer.optional(event.service, 255),
        logger=sanitizer.optional(event.logger, 255),
        exception_type=sanitizer.optional(event.exception_type, 200),
        http_method=sanitizer.optional(event.http_method),
        http_path=sanitizer.optional(event.http_path, 500),
    )


def _preview_groups(
    groups: tuple[IssueGroup, ...],
    events: tuple[NormalizedLogEvent, ...],
    lines: Sequence[str],
    sanitizer: _OutputSanitizer,
) -> tuple[PreviewIssueGroup, ...]:
    members: dict[str, list[NormalizedLogEvent]] = {}
    for event in events:
        if event.is_issue:
            fingerprint = GroupFingerprint.from_key(build_issue_key(event)).value
            bucket = members.setdefault(fingerprint, [])
            if len(bucket) < 3:
                bucket.append(event)
    presented: list[PreviewIssueGroup] = []
    for group in groups:
        representatives = members[group.fingerprint.value]
        first = representatives[0]
        key = build_issue_key(first)
        samples: list[PreviewSample] = []
        for event in representatives:
            excerpt = event.message
            if event.source_format is not DetectedFormat.JSON_LINES:
                continuation = lines[event.line_start : event.line_end]
                if continuation:
                    excerpt += "\n" + "\n".join(continuation)
            safe = sanitizer.apply(excerpt, 1200)
            samples.append(
                PreviewSample(
                    line_start=event.line_start,
                    line_end=event.line_end,
                    occurred_at=event.timestamp,
                    excerpt=safe.text,
                    truncated=safe.truncated,
                )
            )
        presented.append(
            PreviewIssueGroup(
                id=group.id,
                fingerprint=group.fingerprint.value,
                fingerprint_version=group.fingerprint.version,
                severity=group.severity,
                normalized_message=sanitizer.text(
                    normalize_message(sanitizer.text(first.message)), 1000
                ),
                exception_type=sanitizer.optional(first.exception_type, 200),
                logger=sanitizer.optional(first.logger, 255),
                http_method=sanitizer.optional(first.http_method),
                http_path=sanitizer.optional(key.http_path, 500),
                http_status=group.http_status,
                occurrences=group.occurrences,
                first_seen=group.first_seen,
                last_seen=group.last_seen,
                samples=tuple(samples),
            )
        )
    return tuple(presented)


def preview_log(
    filename: str,
    content: bytes,
    requested: LogFormat,
    max_bytes: int,
    *,
    context_file: tuple[str, bytes] | None = None,
    application: str | None = None,
    context_max_bytes: int = CONTRACT_CONTEXT_MAX_BYTES,
) -> PreviewResponse:
    validated = validate_inputs(
        (filename, content),
        context_file,
        application=application,
        requested_format=requested.value,
        log_max_bytes=max_bytes,
        context_max_bytes=context_max_bytes,
    )
    lines = split_lines(validated.log_file.text)
    result = parse_log(lines, requested, DEFAULT_PARSERS)
    counts = dict.fromkeys(Severity, 0)
    for event in result.events:
        counts[event.level] += 1
    analysis_id, created_at = uuid4(), datetime.now(UTC)
    groups = group_issues(result.events, analysis_id=analysis_id, created_at=created_at)
    statistics = build_statistics(result, groups)
    sanitizer = _OutputSanitizer()
    events = tuple(_safe_event(event, sanitizer) for event in result.events[:PREVIEW_EVENT_LIMIT])
    presented_groups = _preview_groups(groups, result.events, lines, sanitizer)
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
    presented_context = None
    if context is not None:
        assert validated.context_file is not None
        sanitizer.apply(validated.context_file.text)
        sanitizer.apply(validated.context_file.filename[:-3])
        presented_context = PreviewContext(
            filename=context.original_filename,
            original_size_bytes=context.original_size_bytes,
            sanitized_markdown=context.sanitized_markdown,
            sanitizer_version=context.sanitizer_version,
        )
    safe_filename = sanitizer.text(validated.log_file.filename, 255)
    safe_application = sanitizer.optional(validated.application, 120)
    warnings = [
        PreviewWarning(
            code=warning.code, message=warning.message, affected_lines=warning.affected_lines
        )
        for warning in build_quality_warnings(
            result, analysis_id=analysis_id, created_at=created_at
        )
    ]
    if sanitizer.redaction_count:
        warnings.append(
            PreviewWarning(
                code="REDACTION_APPLIED", message="Se han ocultado patrones sensibles conocidos."
            )
        )
    if sanitizer.truncated_texts:
        warnings.append(
            PreviewWarning(
                code="TRUNCATED_SAMPLE", message="Se han recortado textos de presentacion."
            )
        )
    return PreviewResponse.model_validate(
        {
            "filename": safe_filename,
            "application": safe_application,
            "detected_format": result.source_format,
            "total_lines": result.total_lines,
            "total_events": len(result.events),
            "unparsed_lines": result.unparsed_lines,
            "blank_lines": result.blank_lines,
            "severity_counts": counts,
            "events": events,
            "events_truncated": len(result.events) > PREVIEW_EVENT_LIMIT,
            "statistics": stats_payload,
            "groups": presented_groups,
            "warnings": tuple(warnings),
            "context": presented_context,
            "sanitization": PreviewSanitization(
                version=SANITIZER_VERSION,
                redaction_count=sanitizer.redaction_count,
                truncated_texts=sanitizer.truncated_texts,
            ),
        }
    )
