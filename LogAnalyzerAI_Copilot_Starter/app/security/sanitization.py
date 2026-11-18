"""T15: redaccion determinista de patrones conocidos, sin garantizar anonimato."""

import hashlib
import ipaddress
import re
from dataclasses import dataclass
from datetime import datetime
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from uuid import UUID

from pydantic import ValidationError

from app.domain.snapshots import SanitizedContext
from app.security.upload_validation import ValidatedTextFile

SANITIZER_VERSION = "1.1"
TRUNCATION_MARKER = "...[truncado]"

_SENSITIVE_NAMES = (
    r"api[_-]?key|x[_-]?api[_-]?key|(?:x[_-]?goog|google|gemini)[_-]?api[_-]?key|"
    r"password|passwd|pwd|secret|client[_-]?secret|"
    r"secret[_-]?key|access[_-]?key|aws[_-]?(?:secret[_-]?access[_-]?key|"
    r"access[_-]?key[_-]?id|session[_-]?token)|"
    r"access[_-]?token|refresh[_-]?token|id[_-]?token|token|auth|"
    r"requested[_-]?session[_-]?id|session[_-]?id|jsessionid|session|"
    r"credentials?|private[_-]?key"
)
_VALUE = r""""(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|[^\s,;&<>\[\]{}"']+"""
_ASSIGNMENT = re.compile(
    rf"""(?P<prefix>(?<![\w-])(?P<quote>["']?)(?:--?)?"""
    rf"""(?:[A-Za-z_][\w-]{{0,63}}\.){{0,8}}(?:{_SENSITIVE_NAMES})"""
    rf"""(?P=quote)[ \t]*[:=][ \t]*)(?P<value>{_VALUE})""",
    re.IGNORECASE,
)
_BEARER = re.compile(r"\b(?P<prefix>Bearer[ \t]+)(?P<value>[A-Za-z0-9._~+/=-]+)", re.IGNORECASE)
_EMAIL = re.compile(r"(?<![\w.+-])[\w.+-]+@[\w-]+(?:\.[\w-]+)+(?![\w-]|\.[\w-])")
_MARKER = re.compile(r"\[REDACTED_[A-Z_]+\]")
_HEADERS = re.compile(
    r"""(?P<prefix>(?<![\w-])(?P<quote>["']?)(?:authorization|proxy[_-]?authorization|"""
    r"""cookie|set[_-]?cookie)(?P=quote)[ \t]*[:=][ \t]*)"""
    r"""(?P<value>"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|[^\r\n]+)""",
    re.IGNORECASE,
)
_URL = re.compile(r"""\b[A-Za-z][A-Za-z0-9+.-]*://[^\s<>"'`(){}]+""")
_QUERY_PARAMETER = re.compile(
    r"""(?P<prefix>[?&#;])(?P<parameters>[^\s"'<>{}()\[\]?#&;=]+=[^\s"'<>{}()?#&;]*)"""
)
_IPV4 = re.compile(r"(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?!\w|\.\d)")
_IPV6 = re.compile(
    r"(?<![\w:])(?:[0-9A-Fa-f]{0,4}:){2,7}"
    r"(?:[0-9A-Fa-f]{0,4}|(?:\d{1,3}\.){3}\d{1,3})"
    r"(?:%[A-Za-z0-9_.-]{1,64})?(?!\w|:|\.\d)"
)
_PRIVATE_KEY = re.compile(
    r"-----BEGIN (?P<kind>(?:(?:RSA|EC|DSA|OPENSSH|ENCRYPTED) )?PRIVATE KEY)-----"
    r"[\s\S]*?(?:-----END (?P=kind)-----|\Z)"
)
_TOKEN = re.compile(
    r"(?<!\w)(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|"
    r"AIza[A-Za-z0-9_-]{35}(?![A-Za-z0-9_-])|"
    r"sk-[A-Za-z0-9_-]{16,}|(?:AKIA|ASIA)[A-Z0-9]{16}|"
    r"eyJ[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]*)(?!\w)"
)
_UNSAFE_CHARACTERS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\ud800-\udfff]")
_SENSITIVE_KEYS = frozenset(
    {
        "apikey",
        "xapikey",
        "xgoogapikey",
        "googleapikey",
        "geminiapikey",
        "key",
        "password",
        "passwd",
        "pwd",
        "secret",
        "secretkey",
        "accesskey",
        "awssecretaccesskey",
        "awsaccesskeyid",
        "awssessiontoken",
        "clientsecret",
        "accesstoken",
        "refreshtoken",
        "idtoken",
        "token",
        "auth",
        "authorization",
        "proxyauthorization",
        "requestedsessionid",
        "sessionid",
        "jsessionid",
        "session",
        "credential",
        "credentials",
        "privatekey",
        "cookie",
        "setcookie",
    }
)


def _sanitize_parameters(value: str) -> tuple[str, int]:
    pairs = parse_qsl(value, keep_blank_values=True, max_num_fields=1000)
    sanitized: list[tuple[str, str]] = []
    redactions = 0
    for key, content in pairs:
        normalized = key.rsplit(".", 1)[-1].lower().replace("_", "").replace("-", "")
        if normalized in _SENSITIVE_KEYS and content and not _MARKER.fullmatch(content):
            content = "[REDACTED_SECRET]"
            redactions += 1
        sanitized.append((key, content))
    return (urlencode(sanitized, safe="[]"), redactions) if redactions else (value, 0)


def _sanitize_url(value: str) -> tuple[str, int]:
    try:
        parts = urlsplit(value)
        netloc = parts.netloc
        redactions = 0
        if "@" in netloc:
            netloc = netloc.rsplit("@", 1)[1]
            redactions += 1
        if parts.hostname:
            try:
                ipaddress.ip_address(parts.hostname)
            except ValueError:
                pass
            else:
                port = parts.port
                netloc = "redacted.invalid" + (f":{port}" if port is not None else "")
                redactions += 1
        query, query_count = _sanitize_parameters(parts.query)
        fragment, fragment_count = _sanitize_parameters(parts.fragment)
        redactions += query_count + fragment_count
        if not redactions:
            return value, 0
        return urlunsplit((parts.scheme, netloc, parts.path, query, fragment)), redactions
    except ValueError:
        return "[REDACTED_URL]", 1


@dataclass(frozen=True, slots=True, kw_only=True)
class SanitizationResult:
    text: str
    redaction_count: int
    truncated: bool = False


def sanitize_text(text: str, *, max_chars: int | None = None) -> SanitizationResult:
    """Redacta el texto completo antes de limitar su presentacion por caracteres."""
    if max_chars is not None and (
        isinstance(max_chars, bool)
        or not isinstance(max_chars, int)
        or max_chars < len(TRUNCATION_MARKER)
    ):
        raise ValueError("El limite debe permitir el marcador de truncado completo")
    redactions = 0

    def redact_value(match: re.Match[str], marker: str) -> str:
        nonlocal redactions
        value = match["value"]
        quote = value[0] if value.startswith(('"', "'")) else ""
        inner = value[1:-1] if quote else value
        if not inner or _MARKER.fullmatch(inner):
            return match[0]
        redactions += 1
        return f"{match['prefix']}{quote}{marker}{quote}"

    def redact_url(match: re.Match[str]) -> str:
        nonlocal redactions
        replacement, count = _sanitize_url(match[0])
        redactions += count
        return replacement

    def redact_ip(match: re.Match[str]) -> str:
        nonlocal redactions
        address = match[0].rstrip(".")
        try:
            ipaddress.ip_address(address)
        except ValueError:
            return match[0]
        redactions += 1
        return "[REDACTED_IP]" + match[0][len(address) :]

    def redact_parameter(match: re.Match[str]) -> str:
        nonlocal redactions
        replacement, count = _sanitize_parameters(match["parameters"])
        redactions += count
        return match["prefix"] + replacement

    sanitized, count = _PRIVATE_KEY.subn("[REDACTED_PRIVATE_KEY]", text)
    redactions += count
    sanitized = _URL.sub(redact_url, sanitized)
    sanitized = _QUERY_PARAMETER.sub(redact_parameter, sanitized)
    sanitized = _HEADERS.sub(lambda match: redact_value(match, "[REDACTED_AUTH]"), sanitized)
    sanitized = _ASSIGNMENT.sub(lambda match: redact_value(match, "[REDACTED_SECRET]"), sanitized)
    sanitized = _BEARER.sub(lambda match: redact_value(match, "[REDACTED_TOKEN]"), sanitized)
    sanitized, count = _TOKEN.subn("[REDACTED_TOKEN]", sanitized)
    redactions += count
    sanitized, count = _EMAIL.subn("[REDACTED_EMAIL]", sanitized)
    redactions += count
    sanitized = _IPV6.sub(redact_ip, sanitized)
    sanitized = _IPV4.sub(redact_ip, sanitized)
    sanitized = _UNSAFE_CHARACTERS.sub(
        lambda match: (
            f"\\u{ord(match[0]):04x}" if ord(match[0]) > 127 else f"\\x{ord(match[0]):02x}"
        ),
        sanitized,
    )
    truncated = max_chars is not None and len(sanitized) > max_chars
    if truncated and max_chars is not None:
        sanitized = sanitized[: max_chars - len(TRUNCATION_MARKER)] + TRUNCATION_MARKER
    return SanitizationResult(text=sanitized, redaction_count=redactions, truncated=truncated)


def sanitize_excerpt(text: str) -> SanitizationResult:
    """Prepara un extracto de hasta 1200 caracteres, sin seleccionar muestras."""
    return sanitize_text(text, max_chars=1200)


def sanitize_context(
    context_file: ValidatedTextFile | None, *, analysis_id: UUID, created_at: datetime
) -> SanitizedContext | None:
    """Prepara C4 con hash del texto depurado; no persiste ni interpreta Markdown."""
    if context_file is None:
        return None
    if not context_file.filename.lower().endswith(".md"):
        raise ValueError("El contexto validado debe tener extension .md")
    sanitized = sanitize_text(context_file.text)
    name = sanitize_text(context_file.filename[:-3], max_chars=252).text + ".md"
    try:
        return SanitizedContext(
            analysis_id=analysis_id,
            original_filename=name,
            sanitized_markdown=sanitized.text,
            sanitized_sha256=hashlib.sha256(sanitized.text.encode("utf-8")).hexdigest(),
            original_size_bytes=context_file.size_bytes,
            sanitizer_version=SANITIZER_VERSION,
            created_at=created_at,
        )
    except ValidationError:
        raise ValueError("No se pudo preparar el contexto saneado") from None
