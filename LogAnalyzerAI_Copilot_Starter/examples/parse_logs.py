"""Demo local de parsers con datos sinteticos, sin persistencia ni IA."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from app.core.config import CONTRACT_LOG_MAX_BYTES
from app.core.errors import AppError
from app.domain.events import LogFormat
from app.parsers.base import split_lines
from app.parsers.detector import parse_log
from app.parsers.registry import DEFAULT_PARSERS


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "log_file",
        nargs="?",
        type=Path,
        default=Path(__file__).with_name("spring_boot.log"),
        help="Log de prueba; por defecto, el ejemplo de Spring Boot.",
    )
    parser.add_argument(
        "--format",
        choices=[item.value for item in LogFormat],
        default=LogFormat.AUTO.value,
        help="Formato solicitado; por defecto, deteccion AUTO.",
    )
    arguments = parser.parse_args()
    log_file: Path = arguments.log_file
    try:
        with log_file.open("rb") as source:
            content = source.read(CONTRACT_LOG_MAX_BYTES + 1)
    except OSError:
        parser.exit(1, "No se pudo leer el archivo indicado.\n")
    if len(content) > CONTRACT_LOG_MAX_BYTES:
        parser.exit(1, "El archivo supera el limite de 2 MiB.\n")
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        parser.exit(1, "El archivo debe estar codificado en UTF-8.\n")
    try:
        result = parse_log(split_lines(text), LogFormat(arguments.format), DEFAULT_PARSERS)
    except AppError as error:
        parser.exit(1, f"{error.code.value}: {error.message}\n")
    print(
        json.dumps(
            {
                "filename": log_file.name,
                "detected_format": result.source_format,
                "total_lines": result.total_lines,
                "total_events": len(result.events),
                "unparsed_lines": result.unparsed_lines,
                "blank_lines": result.blank_lines,
                "events": [asdict(event) for event in result.events],
            },
            indent=2,
            default=str,
        )
    )


if __name__ == "__main__":
    main()
