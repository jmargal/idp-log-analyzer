"""Parser falso para probar el contrato C2 y el detector sin depender de parsers concretos."""

from collections.abc import Sequence
from dataclasses import dataclass

from app.domain.events import DetectedFormat, NormalizedLogEvent, Severity
from app.parsers.base import ParseResult, build_parse_result, is_blank


@dataclass(frozen=True)
class PrefixParser:
    """Encabezado = línea que empieza por `prefix`; con `multiline`, las siguientes no vacías
    que no son encabezado se adjuntan al evento abierto (como RB-013)."""

    source_format: DetectedFormat
    prefix: str
    multiline: bool = False

    def parse(self, lines: Sequence[str]) -> ParseResult:
        events: list[NormalizedLogEvent] = []
        start: int | None = None
        end = 0

        def close() -> None:
            if start is not None:
                events.append(
                    NormalizedLogEvent(
                        timestamp=None,
                        level=Severity.ERROR,
                        source_format=self.source_format,
                        message=lines[start - 1][len(self.prefix) :].strip() or "<empty>",
                        line_start=start,
                        line_end=end,
                    )
                )

        for number, line in enumerate(lines, start=1):
            if line.startswith(self.prefix):
                close()
                start = end = number
            elif is_blank(line):
                continue
            elif self.multiline and start is not None:
                end = number
            else:
                close()
                start = None
        close()
        return build_parse_result(self.source_format, lines, events)
