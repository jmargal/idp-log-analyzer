"""Contrato C1 (congelado, ADR-009): evento normalizado transitorio y tipos compartidos.

`NormalizedLogEvent` solo existe en memoria durante el procesamiento: nunca se persiste
ni se envía tal cual a la IA (anexo §4). No depende de FastAPI, ORM ni parsers concretos.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum

EMPTY_MESSAGE_PLACEHOLDER = "<empty>"


class LogFormat(StrEnum):
    """Formato solicitado por el usuario (campo `format` de la subida)."""

    AUTO = "AUTO"
    SPRING_BOOT = "SPRING_BOOT"
    PYTHON_LOGGING = "PYTHON_LOGGING"
    NGINX_ACCESS = "NGINX_ACCESS"
    JSON_LINES = "JSON_LINES"
    GENERIC = "GENERIC"


class DetectedFormat(StrEnum):
    """Perfil efectivo confirmado; nunca `AUTO`."""

    SPRING_BOOT = "SPRING_BOOT"
    PYTHON_LOGGING = "PYTHON_LOGGING"
    NGINX_ACCESS = "NGINX_ACCESS"
    JSON_LINES = "JSON_LINES"
    GENERIC = "GENERIC"


class Severity(StrEnum):
    TRACE = "TRACE"
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARN = "WARN"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"
    UNKNOWN = "UNKNOWN"


ISSUE_SEVERITIES = frozenset({Severity.WARN, Severity.ERROR, Severity.CRITICAL})


class TemporalQuality(StrEnum):
    """Anexo §3.2 (ADR-008): ZONED->UTC, UNZONED->hora local, MIXED/NONE sin timeline."""

    ZONED = "ZONED"
    UNZONED = "UNZONED"
    MIXED = "MIXED"
    NONE = "NONE"


# RB-017: alias admitidos además de los nombres canónicos.
_SEVERITY_ALIASES: dict[str, Severity] = {
    "WARNING": Severity.WARN,
    "FATAL": Severity.CRITICAL,
    "NOTICE": Severity.INFO,
}


def normalize_severity(raw_level: str | None) -> Severity:
    """Normaliza un nivel textual (sin distinguir mayúsculas); desconocido o ausente -> UNKNOWN."""
    if raw_level is None:
        return Severity.UNKNOWN
    token = raw_level.strip().upper()
    if token in _SEVERITY_ALIASES:
        return _SEVERITY_ALIASES[token]
    try:
        return Severity(token)
    except ValueError:
        return Severity.UNKNOWN


def severity_from_http_status(status: int) -> Severity:
    """RB-018: 100-399 INFO, 400-499 WARN, 500-599 ERROR."""
    if 100 <= status <= 399:
        return Severity.INFO
    if 400 <= status <= 499:
        return Severity.WARN
    if 500 <= status <= 599:
        return Severity.ERROR
    raise ValueError(f"Código HTTP fuera de rango: {status}")


@dataclass(frozen=True, slots=True, kw_only=True)
class NormalizedLogEvent:
    """Evento lógico reconocido por un parser.

    Invariantes (se validan al construir):
    - `1 <= line_start <= line_end` (rango de líneas físicas, base 1).
    - `message` no vacío; si el origen no trae texto, usar `EMPTY_MESSAGE_PLACEHOLDER`.
    - `timestamp` con zona se convierte a UTC; sin zona se conserva tal cual (nunca se asume UTC).
    - `http_status` en 100..599; `http_path` sin query string ni fragmento.
    - `message` es el texto del encabezado; las líneas de continuación no se copian aquí:
      se recuperan, si hace falta, mediante `line_start..line_end` sobre el texto transitorio.
    """

    timestamp: datetime | None
    level: Severity
    source_format: DetectedFormat
    message: str
    line_start: int
    line_end: int
    service: str | None = None
    logger: str | None = None
    exception_type: str | None = None
    http_status: int | None = None
    http_method: str | None = None
    http_path: str | None = None

    def __post_init__(self) -> None:
        if self.line_start < 1 or self.line_end < self.line_start:
            raise ValueError(f"Rango de líneas inválido: {self.line_start}..{self.line_end}")
        if not self.message.strip():
            raise ValueError("message no puede estar vacío")
        if self.http_status is not None and not 100 <= self.http_status <= 599:
            raise ValueError(f"http_status fuera de rango: {self.http_status}")
        if self.http_path is not None and ("?" in self.http_path or "#" in self.http_path):
            raise ValueError("http_path no puede contener query string ni fragmento")
        if self.timestamp is not None and self.timestamp.tzinfo is not None:
            # dataclass congelada: única forma de normalizar en la construcción.
            object.__setattr__(self, "timestamp", self.timestamp.astimezone(UTC))

    @property
    def is_issue(self) -> bool:
        return self.level in ISSUE_SEVERITIES

    @property
    def has_zoned_timestamp(self) -> bool:
        return self.timestamp is not None and self.timestamp.tzinfo is not None
