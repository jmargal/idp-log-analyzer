"""C6: consultas tipadas, paginacion y restricciones independientes de SQLite."""

from datetime import UTC, datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from app.domain.events import Severity
from app.domain.persistence import AnalysisQuery, GroupQuery, Page


def test_query_defaults_and_page_boundaries() -> None:
    assert AnalysisQuery().sort == "created_at_desc"
    assert GroupQuery().sort == "occurrences_desc"
    page = Page[int](items=(1, 2), total=3, page=1, page_size=2)
    assert page.total_pages == 2 and page.has_next
    empty = Page[int](items=(), total=0)
    assert empty.total_pages == 0 and not empty.has_next


@pytest.mark.parametrize("query_type", [AnalysisQuery, GroupQuery])
@pytest.mark.parametrize(
    "field,value",
    [
        ("page", 0),
        ("page", True),
        ("page_size", 0),
        ("page_size", 101),
        ("sort", "DROP TABLE analyses"),
    ],
)
def test_invalid_queries_are_rejected(
    query_type: type[AnalysisQuery] | type[GroupQuery], field: str, value: object
) -> None:
    with pytest.raises(ValidationError):
        query_type.model_validate({field: value})


def test_query_dates_are_aware_normalized_and_ordered() -> None:
    local = datetime(2026, 11, 9, 14, tzinfo=timezone(timedelta(hours=2)))
    assert AnalysisQuery(created_from=local).created_from == datetime(2026, 11, 9, 12, tzinfo=UTC)
    with pytest.raises(ValidationError):
        AnalysisQuery(created_from=local.replace(tzinfo=None))
    with pytest.raises(ValidationError):
        AnalysisQuery(created_from=local, created_to=local - timedelta(seconds=1))


def test_filters_are_bounded_and_do_not_accept_non_issue_severity() -> None:
    for application in ("", " ", "x" * 121):
        with pytest.raises(ValidationError):
            AnalysisQuery(application=application)
    for exception in ("", " ", "x" * 201):
        with pytest.raises(ValidationError):
            GroupQuery(exception_type=exception)
    with pytest.raises(ValidationError):
        GroupQuery.model_validate({"severity": Severity.INFO})
    with pytest.raises(ValidationError):
        AnalysisQuery.model_validate({"detected_format": "AUTO"})


def test_queries_are_immutable_and_extra_fields_are_rejected() -> None:
    with pytest.raises(ValidationError):
        AnalysisQuery.model_validate({"raw_log": "No permitido"})
    with pytest.raises(ValidationError):
        AnalysisQuery().page = 3  # type: ignore[misc]
