"""Logging técnico de la propia API (nunca contenido de logs analizados ni secretos)."""

import logging
from urllib.parse import urlsplit


class _AccessLogFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        if not isinstance(record.args, tuple) or len(record.args) != 5:
            return False
        client, method, target, version, status = record.args
        if not isinstance(target, str):
            return False
        try:
            path = urlsplit(target).path or "/"
        except ValueError:
            path = "/[ruta-no-valida]"
        record.args = (client, method, path, version, status)
        return True


def configure_logging(level: str) -> None:
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    access = logging.getLogger("uvicorn.access")
    if not any(isinstance(item, _AccessLogFilter) for item in access.filters):
        access.addFilter(_AccessLogFilter())
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
