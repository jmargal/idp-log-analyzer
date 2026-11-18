"""Registro de los cuatro parsers del MVP (T10). Inmutable: no se registran parsers en runtime."""

from collections.abc import Mapping
from types import MappingProxyType

from app.domain.events import DetectedFormat
from app.parsers.base import LogParser
from app.parsers.generic import GenericParser
from app.parsers.json_lines import JsonLinesParser
from app.parsers.nginx_access import NginxAccessParser
from app.parsers.python_logging import PythonLoggingParser
from app.parsers.spring_boot import SpringBootParser

_PARSERS: dict[DetectedFormat, LogParser] = {
    DetectedFormat.SPRING_BOOT: SpringBootParser(),
    DetectedFormat.PYTHON_LOGGING: PythonLoggingParser(),
    DetectedFormat.NGINX_ACCESS: NginxAccessParser(),
    DetectedFormat.JSON_LINES: JsonLinesParser(),
    DetectedFormat.GENERIC: GenericParser(),
}

DEFAULT_PARSERS: Mapping[DetectedFormat, LogParser] = MappingProxyType(_PARSERS)
