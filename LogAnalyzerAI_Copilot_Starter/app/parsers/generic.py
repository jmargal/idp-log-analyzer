"""Registros de texto sin estructura inferida (ADR-037)."""

from collections.abc import Sequence

from app.domain.events import DetectedFormat, NormalizedLogEvent, Severity
from app.parsers.base import ParseResult, build_parse_result, is_blank


class GenericParser:
    source_format: DetectedFormat = DetectedFormat.GENERIC

    def parse(self, lines: Sequence[str]) -> ParseResult:
        events = [
            NormalizedLogEvent(
                timestamp=None,
                level=Severity.UNKNOWN,
                source_format=self.source_format,
                message=line,
                line_start=number,
                line_end=number,
            )
            for number, line in enumerate(lines, start=1)
            if not is_blank(line)
        ]
        return build_parse_result(self.source_format, lines, events)
