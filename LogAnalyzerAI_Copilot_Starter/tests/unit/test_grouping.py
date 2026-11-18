"""RB-024..028: equivalencias conservadoras y limites antes de presentar grupos."""

from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

import pytest

from app.domain.events import DetectedFormat, LogFormat, NormalizedLogEvent, Severity
from app.domain.snapshots import IssueGroup
from app.parsers.base import split_lines
from app.parsers.detector import parse_log
from app.parsers.registry import DEFAULT_PARSERS
from app.services.grouping import group_issues, normalize_message

ANALYSIS_ID = UUID("11111111-1111-4111-8111-111111111111")
CREATED_AT = datetime(2026, 11, 9, 12, tzinfo=UTC)
FIRST_UUID = "550e8400-e29b-41d4-a716-446655440000"
SECOND_UUID = "8e4d6352-83ea-4a46-90a0-8876e8f00457"
BASE_EVENT = NormalizedLogEvent(
    timestamp=CREATED_AT,
    level=Severity.ERROR,
    source_format=DetectedFormat.JSON_LINES,
    message="Consulta fallida pedidoId=101",
    logger="app.Repository",
    exception_type="app.TimeoutException",
    line_start=1,
    line_end=1,
)


def _groups(*events: NormalizedLogEvent) -> tuple[IssueGroup, ...]:
    return group_issues(events, analysis_id=ANALYSIS_ID, created_at=CREATED_AT)


def _event_with_text(field: str, text: str) -> NormalizedLogEvent:
    if field == "message":
        return replace(BASE_EVENT, message=text)
    if field == "exception_type":
        return replace(BASE_EVENT, exception_type=text)
    if field == "logger":
        return replace(BASE_EVENT, logger=text)
    if field == "http_path":
        return replace(BASE_EVENT, http_path=text)
    raise ValueError("Campo de texto no previsto por el test")


def test_declared_ids_and_uuid_are_normalized() -> None:
    assert normalize_message(f"Fallo pedidoId=101 trace={FIRST_UUID}") == (
        "Fallo pedidoId=<ID> trace=<UUID>"
    )
    assert normalize_message(f"Fallo pedidoId={FIRST_UUID}") == "Fallo pedidoId=<ID>"


def test_variables_must_be_declared_explicitly() -> None:
    assert normalize_message("requestId=10 error=404") == "requestId=10 error=404"
    assert normalize_message(
        "requestId=10 error=404", variable_fields=frozenset({"requestId"})
    ) == ("requestId=<ID> error=404")


@pytest.mark.parametrize("field", ["", "a|b", "status.code"])
def test_invalid_variable_declarations_are_rejected(field: str) -> None:
    with pytest.raises(ValueError):
        normalize_message("error=404", variable_fields=frozenset({field}))


@pytest.mark.parametrize(
    "message",
    [
        "Fallo 404 error=1042 port=8080",
        "Fallo 500 error=1043 port=8081",
        "  Fallo\ncon espacios finales  ",
        "otroPedidoId=101",
        "app.pedidoId=101",
        "pedidoId=101.5",
    ],
)
def test_uncertain_or_significant_text_is_preserved(message: str) -> None:
    assert normalize_message(message) == message


def test_equivalent_issues_merge_and_other_levels_do_not_form_groups() -> None:
    events = (
        BASE_EVENT,
        replace(BASE_EVENT, message="Consulta fallida pedidoId=102", line_start=2, line_end=2),
        replace(BASE_EVENT, level=Severity.INFO, line_start=3, line_end=3),
    )
    groups = _groups(*events)
    assert len(groups) == 1
    assert groups[0].occurrences == 2
    assert groups[0].analysis_id == ANALYSIS_ID
    assert groups[0].normalized_message == "Consulta fallida pedidoId=<ID>"
    assert groups[0].samples == ()
    assert groups[0].fingerprint.version == "1.0"


@pytest.mark.parametrize(
    "event",
    [
        pytest.param(replace(BASE_EVENT, level=Severity.WARN), id="warn"),
        pytest.param(replace(BASE_EVENT, level=Severity.CRITICAL), id="critical"),
        pytest.param(replace(BASE_EVENT, source_format=DetectedFormat.SPRING_BOOT), id="format"),
        pytest.param(replace(BASE_EVENT, logger="other.Repository"), id="logger"),
        pytest.param(replace(BASE_EVENT, exception_type="other.TimeoutException"), id="exception"),
        pytest.param(replace(BASE_EVENT, http_method="POST"), id="method"),
        pytest.param(replace(BASE_EVENT, http_path="/orders/123"), id="path"),
        pytest.param(replace(BASE_EVENT, http_status=404), id="status"),
        pytest.param(replace(BASE_EVENT, message="Otro fallo pedidoId=101"), id="message"),
    ],
)
def test_discriminants_keep_groups_separate(event: NormalizedLogEvent) -> None:
    groups = _groups(BASE_EVENT, event)
    assert len(groups) == 2
    assert len({group.fingerprint.value for group in groups}) == 2
    assert sum(group.occurrences for group in groups) == 2


def test_uuid_path_segments_merge_but_numeric_paths_do_not() -> None:
    first = replace(BASE_EVENT, http_path=f"/orders/{FIRST_UUID}")
    second = replace(BASE_EVENT, http_path=f"/orders/{SECOND_UUID}")
    assert len(_groups(first, second)) == 1
    assert _groups(first)[0].http_path == "/orders/<UUID>"
    assert (
        len(
            _groups(
                replace(first, http_path="/orders/123"), replace(first, http_path="/orders/456")
            )
        )
        == 2
    )


@pytest.mark.parametrize(
    ("field", "output_field", "limit"),
    [
        ("message", "normalized_message", 1000),
        ("exception_type", "exception_type", 200),
        ("logger", "logger", 255),
        ("http_path", "http_path", 500),
    ],
)
def test_fingerprint_uses_complete_text_before_presentation_is_truncated(
    field: str, output_field: str, limit: int
) -> None:
    prefix = "x" * limit
    groups = _groups(
        _event_with_text(field, prefix + "A"),
        _event_with_text(field, prefix + "B"),
    )
    assert len(groups) == 2
    assert groups[0].fingerprint != groups[1].fingerprint
    first_text = getattr(groups[0], output_field)
    assert first_text == getattr(groups[1], output_field)
    assert len(first_text) == limit
    assert first_text.endswith("...[truncado]")


def test_special_characters_have_visible_distinct_utf8_representations() -> None:
    assert normalize_message("Fallo\x00\ud800") == r"Fallo\0\ud800"
    texts = ("Fallo\x00", r"Fallo\0", "Fallo\ud800", r"Fallo\ud800", "Fallo\ud801")
    normalized = [normalize_message(text) for text in texts]
    assert len(set(normalized)) == len(texts)
    assert all("\x00" not in text for text in normalized)
    assert all(text.encode("utf-8") for text in normalized)
    assert len(_groups(*(replace(BASE_EVENT, message=text) for text in texts))) == len(texts)


def test_group_times_are_comparable_and_not_input_order_dependent() -> None:
    earlier = datetime(2026, 11, 9, 10, tzinfo=UTC)
    group = _groups(BASE_EVENT, replace(BASE_EVENT, timestamp=earlier))[0]
    assert group.first_seen == earlier
    assert group.last_seen == CREATED_AT


def test_a_naive_non_issue_disables_group_times_for_the_whole_analysis() -> None:
    naive_info = replace(BASE_EVENT, level=Severity.INFO, timestamp=CREATED_AT.replace(tzinfo=None))
    group = _groups(BASE_EVENT, naive_info)[0]
    assert group.first_seen is None
    assert group.last_seen is None


@pytest.mark.parametrize("level", [Severity.TRACE, Severity.DEBUG, Severity.INFO, Severity.UNKNOWN])
def test_no_issue_groups_for_other_levels(level: Severity) -> None:
    assert _groups(replace(BASE_EVENT, level=level)) == ()


def test_empty_input_produces_no_groups() -> None:
    assert _groups() == ()


def test_fingerprints_are_stable_but_group_ids_are_new() -> None:
    first = _groups(BASE_EVENT)[0]
    second = _groups(BASE_EVENT)[0]
    assert first.fingerprint == second.fingerprint
    assert first.id != second.id
    assert first.id.version == second.id.version == 4


@pytest.mark.parametrize(
    ("first_message", "second_message"),
    [
        ("HTTP 404", "HTTP 500"),
        ("error=1042", "error=1043"),
        ("port=8080", "port=8081"),
        ("retry=2", "retry=3"),
        ("Fallo", "fallo"),
        ("Fallo ", "Fallo"),
        ("Fallo\nconsulta", "Fallo consulta"),
    ],
)
def test_significant_message_differences_never_merge(
    first_message: str, second_message: str
) -> None:
    assert (
        len(
            _groups(
                replace(BASE_EVENT, message=first_message),
                replace(BASE_EVENT, message=second_message),
            )
        )
        == 2
    )


@pytest.mark.parametrize(("first_status", "second_status"), [(404, 500), (500, 503)])
def test_different_http_statuses_never_merge(first_status: int, second_status: int) -> None:
    assert (
        len(
            _groups(
                replace(BASE_EVENT, http_status=first_status),
                replace(BASE_EVENT, http_status=second_status),
            )
        )
        == 2
    )


def test_variable_policy_is_applied_by_the_grouper() -> None:
    events = (BASE_EVENT, replace(BASE_EVENT, message="Consulta fallida pedidoId=102"))
    assert (
        len(
            group_issues(
                events,
                analysis_id=ANALYSIS_ID,
                created_at=CREATED_AT,
                variable_fields=frozenset(),
            )
        )
        == 2
    )
    requested = tuple(
        replace(event, message=event.message.replace("pedidoId", "requestId")) for event in events
    )
    assert (
        len(
            group_issues(
                requested,
                analysis_id=ANALYSIS_ID,
                created_at=CREATED_AT,
                variable_fields=frozenset({"requestId"}),
            )
        )
        == 1
    )


@pytest.mark.parametrize(
    ("field", "output_field", "limit"),
    [
        ("message", "normalized_message", 1000),
        ("exception_type", "exception_type", 200),
        ("logger", "logger", 255),
        ("http_path", "http_path", 500),
    ],
)
def test_text_at_the_exact_presentation_limit_is_not_truncated(
    field: str, output_field: str, limit: int
) -> None:
    text = "x" * limit
    group = _groups(_event_with_text(field, text))[0]
    assert getattr(group, output_field) == text


@pytest.mark.parametrize(
    ("first_path", "second_path"),
    [
        (f"/orders/item-{FIRST_UUID}", f"/orders/item-{SECOND_UUID}"),
        ("/cart;jsessionid=A", "/cart;jsessionid=B"),
        ("/orders/123", "/orders/456"),
    ],
)
def test_uncertain_path_parameters_remain_distinct(first_path: str, second_path: str) -> None:
    groups = _groups(
        replace(BASE_EVENT, http_path=first_path),
        replace(BASE_EVENT, http_path=second_path),
    )
    assert len(groups) == 2
    assert {group.http_path for group in groups} == {first_path, second_path}


def test_control_representations_also_apply_to_metadata() -> None:
    group = _groups(
        replace(
            BASE_EVENT,
            logger="app\x00Repository",
            exception_type="app.\ud800Failure",
            http_path="/orders/\x00",
            http_method="G\ud801ET",
        )
    )[0]
    assert group.logger == r"app\0Repository"
    assert group.exception_type == r"app.\ud800Failure"
    assert group.http_path == r"/orders/\0"
    assert group.http_method == r"G\ud801ET"
    group.model_dump_json().encode("utf-8")


def test_naive_times_remain_local_without_inventing_a_timezone() -> None:
    later = CREATED_AT.replace(tzinfo=None)
    earlier = later.replace(hour=10)
    group = _groups(
        replace(BASE_EVENT, timestamp=later),
        replace(BASE_EVENT, timestamp=earlier),
    )[0]
    assert group.first_seen == earlier
    assert group.last_seen == later
    assert group.first_seen.tzinfo is None


@pytest.mark.parametrize("timestamps", [(None,), (CREATED_AT, None)])
def test_absent_or_incomplete_group_dates_are_not_invented(
    timestamps: tuple[datetime | None, ...],
) -> None:
    group = _groups(*(replace(BASE_EVENT, timestamp=timestamp) for timestamp in timestamps))[0]
    assert group.first_seen is None
    assert group.last_seen is None


def test_all_groups_lose_their_interval_when_global_time_is_mixed() -> None:
    groups = _groups(
        BASE_EVENT,
        replace(BASE_EVENT, level=Severity.WARN, timestamp=CREATED_AT.replace(tzinfo=None)),
    )
    assert len(groups) == 2
    assert all(group.first_seen is None and group.last_seen is None for group in groups)


def test_group_order_follows_first_appearance() -> None:
    groups = _groups(
        replace(BASE_EVENT, message="Zeta"),
        replace(BASE_EVENT, message="Alfa"),
        replace(BASE_EVENT, message="Zeta"),
    )
    assert [group.normalized_message for group in groups] == ["Zeta", "Alfa"]
    assert [group.occurrences for group in groups] == [2, 1]


def test_operational_creation_date_must_be_utc() -> None:
    with pytest.raises(ValueError):
        group_issues(
            (BASE_EVENT,),
            analysis_id=ANALYSIS_ID,
            created_at=CREATED_AT.replace(tzinfo=None),
        )


def test_fingerprint_is_independent_of_the_analysis_identity() -> None:
    other_analysis = UUID(FIRST_UUID)
    first = _groups(BASE_EVENT)[0]
    second = group_issues((BASE_EVENT,), analysis_id=other_analysis, created_at=CREATED_AT)[0]
    assert first.fingerprint == second.fingerprint
    assert first.analysis_id != second.analysis_id
    assert first.id != second.id


@pytest.mark.parametrize(
    "filename",
    [
        "spring_boot.log",
        "python_logging.log",
        "nginx_access.log",
        "json_lines.jsonl",
        "json_lines_partial.jsonl",
    ],
)
def test_real_parser_examples_keep_fingerprints_when_occurrences_double(filename: str) -> None:
    text = (Path(__file__).resolve().parents[2] / "examples" / filename).read_text(encoding="utf-8")
    original = parse_log(split_lines(text), LogFormat.AUTO, DEFAULT_PARSERS)
    duplicated = parse_log(split_lines(text + "\n" + text), LogFormat.AUTO, DEFAULT_PARSERS)
    groups = _groups(*original.events)
    doubled_groups = _groups(*duplicated.events)
    assert groups
    assert sum(group.occurrences for group in groups) == sum(
        event.is_issue for event in original.events
    )
    assert [group.fingerprint for group in groups] == [
        group.fingerprint for group in doubled_groups
    ]
    assert [2 * group.occurrences for group in groups] == [
        group.occurrences for group in doubled_groups
    ]
    for level in (Severity.WARN, Severity.ERROR, Severity.CRITICAL):
        assert sum(group.occurrences for group in groups if group.severity == level) == sum(
            event.level == level for event in original.events
        )
