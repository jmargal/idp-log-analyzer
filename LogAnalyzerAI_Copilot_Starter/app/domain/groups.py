"""C3: clave de agrupación y huella versionada, sin normalización ni E/S."""

import hashlib
import json
from dataclasses import dataclass
from typing import Literal

from app.domain.events import ISSUE_SEVERITIES, DetectedFormat, Severity

FINGERPRINT_VERSION = "1.0"


@dataclass(frozen=True, slots=True, kw_only=True)
class FingerprintKey:
    """Atributos completos ya normalizados; no truncar antes de calcular la huella."""

    detected_format: DetectedFormat
    severity: Severity
    normalized_message: str
    exception_type: str | None = None
    logger: str | None = None
    http_method: str | None = None
    http_path: str | None = None
    http_status: int | None = None

    def __post_init__(self) -> None:
        if self.severity not in ISSUE_SEVERITIES:
            raise ValueError("severity debe representar una incidencia")
        if not self.normalized_message.strip():
            raise ValueError("normalized_message no puede estar vacío")
        if self.http_status is not None and not 100 <= self.http_status <= 599:
            raise ValueError("http_status fuera de rango")
        if self.http_path is not None and ("?" in self.http_path or "#" in self.http_path):
            raise ValueError("http_path no puede contener query ni fragmento")

    def canonical_bytes(self) -> bytes:
        """JSON compacto, orden fijo, null explícitos y UTF-8; no elimina discriminantes."""
        payload = {
            "fingerprint_version": FINGERPRINT_VERSION,
            "detected_format": self.detected_format,
            "severity": self.severity,
            "exception_type": self.exception_type,
            "normalized_message": self.normalized_message,
            "logger": self.logger,
            "http_method": self.http_method,
            "http_path": self.http_path,
            "http_status": self.http_status,
        }
        try:
            return json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        except UnicodeEncodeError as error:
            raise ValueError("La clave debe contener texto UTF-8 válido tras el saneado") from error


@dataclass(frozen=True, slots=True, kw_only=True)
class GroupFingerprint:
    """Valor persistible de C3; la identidad pública del grupo sigue siendo un UUID propio."""

    value: str
    version: Literal["1.0"] = "1.0"

    def __post_init__(self) -> None:
        if self.version != FINGERPRINT_VERSION:
            raise ValueError("Versión de huella no soportada")
        if len(self.value) != 64 or any(
            character not in "0123456789abcdef" for character in self.value
        ):
            raise ValueError("La huella debe ser SHA-256 hexadecimal en minúsculas")

    @classmethod
    def from_key(cls, key: FingerprintKey) -> "GroupFingerprint":
        return cls(value=hashlib.sha256(key.canonical_bytes()).hexdigest())
