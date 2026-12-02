"""Comparacion determinista entre dos analisis guardados mediante huellas C3.

Solo lee agregados persistidos: no reprocesa logs, no abre archivos ni llama a IA.
Dos grupos se consideran la misma incidencia cuando comparten huella; la huella
incluye formato y severidad, de modo que formatos distintos no coinciden nunca.
"""

from uuid import UUID

from app.core.errors import AppError, ErrorCode
from app.domain.events import Severity
from app.domain.persistence import PersistenceGateway
from app.domain.snapshots import AnalysisSnapshot, IssueGroup
from app.schemas.analyses import (
    AnalysisComparisonDTO,
    ComparedAnalysisDTO,
    ComparisonChange,
    ComparisonSummaryDTO,
    GroupComparisonDTO,
)

MAX_COMPARISON_ITEMS = 200
_CHANGE_ORDER: dict[ComparisonChange, int] = {
    "NEW": 0,
    "INCREASED": 1,
    "DECREASED": 2,
    "RESOLVED": 3,
    "UNCHANGED": 4,
}
_SEVERITY_ORDER = {Severity.CRITICAL: 0, Severity.ERROR: 1, Severity.WARN: 2}


def _analysis(snapshot: AnalysisSnapshot) -> ComparedAnalysisDTO:
    metadata, statistics = snapshot.metadata, snapshot.statistics
    counts = statistics.severity_counts
    return ComparedAnalysisDTO(
        id=metadata.id,
        application=metadata.application_name,
        filename=metadata.original_filename,
        format=metadata.detected_format,
        created_at=metadata.created_at,
        total_events=statistics.total_events,
        issue_events=statistics.issue_events,
        error_count=counts.ERROR + counts.CRITICAL,
        warning_count=counts.WARN,
        unique_issue_groups=statistics.unique_issue_groups,
    )


def _change(baseline: int, current: int) -> ComparisonChange:
    if baseline == 0:
        return "NEW"
    if current == 0:
        return "RESOLVED"
    if current > baseline:
        return "INCREASED"
    if current < baseline:
        return "DECREASED"
    return "UNCHANGED"


def _item(baseline: IssueGroup | None, current: IssueGroup | None) -> GroupComparisonDTO:
    # La huella es identica en ambos lados; se describe con el grupo mas reciente.
    reference = current or baseline
    assert reference is not None
    before = baseline.occurrences if baseline else 0
    after = current.occurrences if current else 0
    return GroupComparisonDTO(
        change=_change(before, after),
        fingerprint=reference.fingerprint.value,
        severity=reference.severity,
        normalized_message=reference.normalized_message,
        exception_type=reference.exception_type,
        logger=reference.logger,
        http_method=reference.http_method,
        http_path=reference.http_path,
        http_status=reference.http_status,
        baseline_group_id=baseline.id if baseline else None,
        current_group_id=current.id if current else None,
        baseline_occurrences=before,
        current_occurrences=after,
        delta=after - before,
    )


def _sort_key(item: GroupComparisonDTO) -> tuple[int, int, int, int, str]:
    return (
        _CHANGE_ORDER[item.change],
        _SEVERITY_ORDER.get(item.severity, len(_SEVERITY_ORDER)),
        -abs(item.delta),
        -max(item.baseline_occurrences, item.current_occurrences),
        item.fingerprint,
    )


def _same_application(first: str | None, second: str | None) -> bool:
    if first is None or second is None:
        return first is second
    return first.casefold() == second.casefold()


def compare_snapshots(
    baseline: AnalysisSnapshot, current: AnalysisSnapshot
) -> AnalysisComparisonDTO:
    """Clasificar cada huella como nueva, resuelta, al alza, a la baja o estable."""
    before = {group.fingerprint.value: group for group in baseline.groups}
    after = {group.fingerprint.value: group for group in current.groups}
    items = sorted(
        (_item(before.get(key), after.get(key)) for key in before.keys() | after.keys()),
        key=_sort_key,
    )
    counts = {change: 0 for change in _CHANGE_ORDER}
    for item in items:
        counts[item.change] += 1
    old, new = _analysis(baseline), _analysis(current)
    return AnalysisComparisonDTO(
        baseline=old,
        current=new,
        same_format=old.format == new.format,
        same_application=_same_application(old.application, new.application),
        summary=ComparisonSummaryDTO(
            new=counts["NEW"],
            increased=counts["INCREASED"],
            decreased=counts["DECREASED"],
            resolved=counts["RESOLVED"],
            unchanged=counts["UNCHANGED"],
            total_events_delta=new.total_events - old.total_events,
            issue_events_delta=new.issue_events - old.issue_events,
            error_count_delta=new.error_count - old.error_count,
            warning_count_delta=new.warning_count - old.warning_count,
        ),
        items_total=len(items),
        items_truncated=len(items) > MAX_COMPARISON_ITEMS,
        items=tuple(items[:MAX_COMPARISON_ITEMS]),
    )


def get_comparison(
    analysis_id: UUID, baseline_id: UUID, gateway: PersistenceGateway
) -> AnalysisComparisonDTO:
    if analysis_id == baseline_id:
        raise AppError(
            ErrorCode.INVALID_FIELD,
            "Selecciona un analisis distinto para comparar.",
            {"fields": ["query.baseline_id"]},
        )
    current = gateway.get(analysis_id)
    baseline = gateway.get(baseline_id)
    if current is None or baseline is None:
        raise AppError(ErrorCode.ANALYSIS_NOT_FOUND)
    return compare_snapshots(baseline, current)
