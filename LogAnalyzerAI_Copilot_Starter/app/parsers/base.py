"""Contrato C2 (congelado, ADR-009): protocolo de parser y resultado de parsing.

Reglas comunes a los cuatro parsers:
- Entrada: líneas físicas obtenidas con `split_lines` (texto ya decodificado).
- Salida: `ParseResult` construido **siempre** con `build_parse_result`.
- Contabilidad exacta: cada línea física pertenece a un evento, es no interpretada o es
  una línea en blanco fuera de eventos (las líneas en blanco nunca son "no interpretadas").
- Un evento empieza y termina en una línea no vacía; puede contener líneas en blanco intermedias.
- `parse` es puro y determinista: sin E/S, red, BD ni IA, y no lanza excepciones por
  contenido mal formado (ese contenido se contabiliza como no interpretado).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from app.domain.events import DetectedFormat, NormalizedLogEvent

_BOM = "\ufeff"


def split_lines(text: str) -> list[str]:
    """Divide en líneas físicas por `\\n`, quitando un `\\r` final y un BOM inicial.

    Un `\\n` final no genera una línea vacía extra. Otros separadores Unicode no dividen.
    """
    if text.startswith(_BOM):
        text = text[len(_BOM) :]
    if not text:
        return []
    lines = text.split("\n")
    if lines[-1] == "":
        lines.pop()
    return [line[:-1] if line.endswith("\r") else line for line in lines]


def is_blank(line: str) -> bool:
    return not line.strip()


@dataclass(frozen=True, slots=True)
class ParseResult:
    """Resultado de un parser.

    Invariante: `covered_lines + unparsed_lines + blank_lines == total_lines`.
    """

    source_format: DetectedFormat
    events: tuple[NormalizedLogEvent, ...]
    total_lines: int
    unparsed_lines: int
    blank_lines: int

    def __post_init__(self) -> None:
        if min(self.total_lines, self.unparsed_lines, self.blank_lines) < 0:
            raise ValueError("Los recuentos de líneas no pueden ser negativos")
        previous_end = 0
        for event in self.events:
            if event.source_format is not self.source_format:
                raise ValueError("Todos los eventos deben tener el source_format del resultado")
            if event.line_start <= previous_end:
                raise ValueError("Eventos desordenados o solapados")
            previous_end = event.line_end
        if previous_end > self.total_lines:
            raise ValueError("Un evento excede el total de líneas")
        if self.covered_lines + self.unparsed_lines + self.blank_lines != self.total_lines:
            raise ValueError("Contabilidad de líneas inconsistente")

    @property
    def covered_lines(self) -> int:
        return sum(event.line_end - event.line_start + 1 for event in self.events)


def build_parse_result(
    source_format: DetectedFormat,
    lines: Sequence[str],
    events: Sequence[NormalizedLogEvent],
) -> ParseResult:
    """Calcula los recuentos a partir de las líneas y los eventos, validando el contrato."""
    covered = [False] * len(lines)
    for event in events:
        if event.line_end > len(lines):
            raise ValueError("Un evento excede el total de líneas")
        if is_blank(lines[event.line_start - 1]) or is_blank(lines[event.line_end - 1]):
            raise ValueError("Un evento debe empezar y terminar en una línea no vacía")
        for index in range(event.line_start - 1, event.line_end):
            covered[index] = True

    unparsed = blank = 0
    for line, is_covered in zip(lines, covered, strict=True):
        if is_covered:
            continue
        if is_blank(line):
            blank += 1
        else:
            unparsed += 1

    return ParseResult(
        source_format=source_format,
        events=tuple(events),
        total_lines=len(lines),
        unparsed_lines=unparsed,
        blank_lines=blank,
    )


class LogParser(Protocol):
    """Interfaz que implementa cada parser concreto (un módulo por formato)."""

    @property
    def source_format(self) -> DetectedFormat: ...

    def parse(self, lines: Sequence[str]) -> ParseResult: ...
