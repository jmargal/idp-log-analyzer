"""Medicion reproducible del analisis transitorio sobre logs sinteticos."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from statistics import mean, median
from time import perf_counter

from app.domain.events import LogFormat
from app.services.preview import preview_log


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--iterations", type=int, default=10)
    args = parser.parse_args()
    if args.iterations < 1:
        parser.error("--iterations debe ser al menos 1")

    examples = Path(__file__).resolve().parents[1] / "examples"
    fixtures = sorted(
        path
        for path in examples.iterdir()
        if path.suffix in {".log", ".jsonl"} and path.name != "json_lines_partial.jsonl"
    )
    results = []
    for fixture in fixtures:
        content = fixture.read_bytes()
        durations = []
        for _ in range(args.iterations):
            started = perf_counter()
            response = preview_log(
                fixture.name,
                content,
                LogFormat.AUTO,
                2 * 1024 * 1024,
            )
            durations.append((perf_counter() - started) * 1000)
        results.append(
            {
                "fixture": fixture.name,
                "bytes": len(content),
                "events": response.total_events,
                "iterations": args.iterations,
                "average_ms": round(mean(durations), 3),
                "median_ms": round(median(durations), 3),
                "maximum_ms": round(max(durations), 3),
                "throughput_mib_s": round(
                    len(content) / (1024 * 1024) / (mean(durations) / 1000), 3
                ),
            }
        )

    print(
        json.dumps(
            {
                "kind": "local-performance-probe",
                "fixtures": results,
                "notice": (
                    "Medicion local sin SLA contractual; el resultado depende del equipo "
                    "y no representa concurrencia productiva."
                ),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
