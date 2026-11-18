"""T25: seleccion y saneado de copias C4 antes de preparar el prompt."""

import hashlib

from app.ai.contracts import DiagnosisRequest
from app.domain.events import Severity
from app.domain.snapshots import AnalysisSnapshot, AnalysisStatistics, HttpErrorRoute, IssueGroup
from app.security.sanitization import SANITIZER_VERSION, sanitize_text

DEFAULT_MAX_GROUPS = 10
MAX_CONTEXT_CHARS = 20_480


def _optional_text(value: str | None, limit: int) -> str | None:
    return None if value is None else sanitize_text(value, max_chars=limit).text


def _sanitize_group(group: IssueGroup) -> IssueGroup:
    samples = tuple(
        sample.model_copy(
            update={
                "sanitized_excerpt": sanitize_text(sample.sanitized_excerpt, max_chars=1200).text
            }
        )
        for sample in sorted(group.samples, key=lambda sample: sample.sample_order)[:3]
    )
    return group.model_copy(
        update={
            "normalized_message": sanitize_text(group.normalized_message, max_chars=1000).text,
            "exception_type": _optional_text(group.exception_type, 200),
            "logger": _optional_text(group.logger, 255),
            "http_method": _optional_text(group.http_method, 32),
            "http_path": _optional_text(group.http_path, 500),
            "samples": samples,
        }
    )


def _sanitize_statistics(statistics: AnalysisStatistics) -> AnalysisStatistics:
    summary = statistics.http_summary
    if summary is None:
        return statistics
    routes: dict[tuple[str, str, int], int] = {}
    for route in summary.top_error_routes:
        key = (
            sanitize_text(route.method, max_chars=32).text,
            sanitize_text(route.path, max_chars=500).text,
            route.status,
        )
        routes[key] = routes.get(key, 0) + route.count
    sanitized = tuple(
        HttpErrorRoute(method=method, path=path, status=status, count=count)
        for (method, path, status), count in sorted(
            routes.items(), key=lambda item: (-item[1], item[0])
        )[:10]
    )
    return statistics.model_copy(
        update={"http_summary": summary.model_copy(update={"top_error_routes": sanitized})}
    )


def prepare_diagnosis_request(
    snapshot: AnalysisSnapshot, *, max_groups: int = DEFAULT_MAX_GROUPS
) -> DiagnosisRequest:
    """Prioriza severidad/frecuencia sin modificar hechos ni identidades del analisis."""
    if isinstance(max_groups, bool) or not isinstance(max_groups, int) or max_groups < 1:
        raise ValueError("El limite de grupos debe ser un entero positivo.")
    severity_order = {Severity.CRITICAL: 0, Severity.ERROR: 1, Severity.WARN: 2}
    selected = sorted(
        snapshot.groups,
        key=lambda group: (severity_order[group.severity], -group.occurrences, str(group.id)),
    )[:max_groups]
    context = snapshot.context
    if context is not None:
        markdown = sanitize_text(context.sanitized_markdown, max_chars=MAX_CONTEXT_CHARS).text
        context = context.model_copy(
            update={
                "original_filename": "contexto.md",
                "sanitized_markdown": markdown,
                "sanitized_sha256": hashlib.sha256(markdown.encode("utf-8")).hexdigest(),
                "sanitizer_version": SANITIZER_VERSION,
            }
        )
    return DiagnosisRequest.model_validate(
        {
            "analysis_id": snapshot.metadata.id,
            "statistics": _sanitize_statistics(snapshot.statistics).model_dump(by_alias=True),
            "groups": tuple(_sanitize_group(group) for group in selected),
            "context": context,
        }
    )
