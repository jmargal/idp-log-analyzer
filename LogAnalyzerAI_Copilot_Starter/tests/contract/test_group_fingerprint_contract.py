"""C3: clave estable sobre atributos ya normalizados (RB-024..029, ADR-013)."""

import dataclasses
import hashlib

import pytest

from app.domain.events import DetectedFormat, Severity
from app.domain.groups import FingerprintKey, GroupFingerprint


def make_key() -> FingerprintKey:
    return FingerprintKey(
        detected_format=DetectedFormat.SPRING_BOOT,
        severity=Severity.ERROR,
        normalized_message="Query timed out",
        exception_type="java.sql.SQLTimeoutException",
    )


def test_canonical_serialization_has_fixed_order_and_explicit_nulls() -> None:
    expected = (
        b'{"fingerprint_version":"1.0","detected_format":"SPRING_BOOT",'
        b'"severity":"ERROR","exception_type":"java.sql.SQLTimeoutException",'
        b'"normalized_message":"Query timed out","logger":null,"http_method":null,'
        b'"http_path":null,"http_status":null}'
    )
    key = make_key()

    assert key.canonical_bytes() == expected
    fingerprint = GroupFingerprint.from_key(key)
    assert fingerprint.version == "1.0"
    assert fingerprint.value == hashlib.sha256(expected).hexdigest()
    assert GroupFingerprint.from_key(dataclasses.replace(key)) == fingerprint


@pytest.mark.parametrize(
    "changed",
    [
        dataclasses.replace(make_key(), detected_format=DetectedFormat.JSON_LINES),
        dataclasses.replace(make_key(), severity=Severity.CRITICAL),
        dataclasses.replace(make_key(), exception_type="other.SQLTimeoutException"),
        dataclasses.replace(make_key(), exception_type="SQLTimeoutException"),
        dataclasses.replace(make_key(), exception_type=None),
        dataclasses.replace(make_key(), normalized_message="Error 1045"),
        dataclasses.replace(make_key(), logger="database"),
        dataclasses.replace(make_key(), http_method="POST"),
        dataclasses.replace(make_key(), http_path="/orders"),
        dataclasses.replace(make_key(), http_status=500),
    ],
)
def test_each_discriminant_changes_the_fingerprint(changed: FingerprintKey) -> None:
    assert GroupFingerprint.from_key(make_key()) != GroupFingerprint.from_key(changed)


def test_http_statuses_and_meaningful_numbers_are_not_erased() -> None:
    key = dataclasses.replace(make_key(), normalized_message="Error 1045", http_status=404)

    for changed in (
        dataclasses.replace(key, normalized_message="Error 1062"),
        dataclasses.replace(key, http_status=500),
    ):
        assert GroupFingerprint.from_key(key) != GroupFingerprint.from_key(changed)


def test_key_is_immutable() -> None:
    with pytest.raises(dataclasses.FrozenInstanceError):
        make_key().normalized_message = "otro"  # type: ignore[misc]


@pytest.mark.parametrize(
    "severity", [Severity.INFO, Severity.UNKNOWN, Severity.DEBUG, Severity.TRACE]
)
def test_only_issue_severities_can_have_fingerprints(severity: Severity) -> None:
    with pytest.raises(ValueError, match="severity"):
        dataclasses.replace(make_key(), severity=severity)


def test_full_key_is_hashed_before_any_display_truncation() -> None:
    key = dataclasses.replace(make_key(), normalized_message="x" * 1000 + "1045")
    changed = dataclasses.replace(key, normalized_message="x" * 1000 + "1062")

    assert GroupFingerprint.from_key(key) != GroupFingerprint.from_key(changed)


def test_pre_normalized_volatile_values_share_the_same_key() -> None:
    key = dataclasses.replace(make_key(), normalized_message="pedidoId=<id> request=<uuid>")
    equivalent = dataclasses.replace(make_key(), normalized_message="pedidoId=<id> request=<uuid>")

    assert GroupFingerprint.from_key(key) == GroupFingerprint.from_key(equivalent)


def test_unicode_is_serialized_as_utf8_without_ascii_escaping() -> None:
    key = dataclasses.replace(make_key(), normalized_message="Conexi\u00f3n fallida")

    assert "Conexi\u00f3n fallida".encode() in key.canonical_bytes()
    assert b"\\u00f3" not in key.canonical_bytes()


def test_surrogates_require_sanitization_before_hashing() -> None:
    with pytest.raises(ValueError, match="UTF-8"):
        GroupFingerprint.from_key(dataclasses.replace(make_key(), normalized_message="\ud800"))


@pytest.mark.parametrize("value", ["", "a" * 63, "A" * 64, "g" * 64])
def test_fingerprint_must_be_lowercase_sha256(value: str) -> None:
    with pytest.raises(ValueError, match="SHA-256"):
        GroupFingerprint(value=value)


@pytest.mark.parametrize("status", [99, 600])
def test_invalid_http_status_is_rejected(status: int) -> None:
    with pytest.raises(ValueError, match="http_status"):
        dataclasses.replace(make_key(), http_status=status)


@pytest.mark.parametrize("path", ["/orders?token=synthetic", "/orders#fragment"])
def test_query_and_fragment_are_rejected(path: str) -> None:
    with pytest.raises(ValueError, match="http_path"):
        dataclasses.replace(make_key(), http_path=path)
