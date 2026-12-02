"""Carga analisis sinteticos de demostracion a traves de la API local.

Genera varias ejecuciones deterministas de cuatro aplicaciones ficticias (Spring
Boot, JSON Lines, Nginx y Python) cuyas incidencias evolucionan entre dias:
aparecen, crecen, bajan o se resuelven. Asi el panel, las estadisticas y la
comparacion tienen datos variados. Todo el contenido es inventado; no usar logs
reales. No solicita diagnosticos IA.

Uso (con el backend arrancado):
    .\\.venv\\Scripts\\python.exe tools\\seed_demo.py
    .\\.venv\\Scripts\\python.exe tools\\seed_demo.py --username demo
    .\\.venv\\Scripts\\python.exe tools\\seed_demo.py --write-dir examples\\demo --no-upload
"""

from __future__ import annotations

import argparse
import getpass
import json
import random
import sys
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx

ANALYSES = "/api/v1/analyses"
FIRST_DAY = datetime(2026, 11, 23, 8, 0, tzinfo=UTC)
CONTEXT = """# Contexto de tienda-pedidos (sintetico)

- Servicio Spring Boot que gestiona pedidos y reserva stock.
- Depende de PostgreSQL (pool de 20 conexiones), Redis como cache y la pasarela de pagos.
- El 26/11 se desplego la version 2.4.0 con un nuevo calculo de descuentos.
- Los timeouts de base de datos suelen coincidir con el cierre contable de las 10:00.
"""


@dataclass(frozen=True, slots=True)
class DemoRun:
    application: str
    filename: str
    content: bytes
    day: int
    context: str | None = None


@dataclass(frozen=True, slots=True)
class Incident:
    level: str
    message: str
    counts: tuple[int, ...]
    exception: str | None = None
    logger: str = "app"


def _instants(rng: random.Random, day: int, total: int) -> Iterator[datetime]:
    """Instantes ordenados repartidos en una jornada de cuatro horas."""
    start = FIRST_DAY + timedelta(days=day)
    offsets = sorted(rng.uniform(0, 4 * 3600) for _ in range(total))
    for offset in offsets:
        yield start + timedelta(seconds=offset)


def _schedule(
    rng: random.Random, incidents: tuple[Incident, ...], run: int, info: int
) -> list[Incident | None]:
    """Mezclar incidencias de la ejecucion con eventos INFO (None)."""
    entries: list[Incident | None] = [None] * info
    for incident in incidents:
        entries += [incident] * incident.counts[run]
    rng.shuffle(entries)
    return entries


def _numbered(rng: random.Random, message: str) -> str:
    return message.replace("{n}", str(rng.randint(1000, 99999)))


SPRING_INCIDENTS = (
    Incident(
        "ERROR",
        "Consulta fallida pedidoId={n}",
        (4, 9, 15, 6, 2),
        "java.sql.SQLTimeoutException: Tiempo de espera agotado",
        "o.tienda.OrderRepository",
    ),
    Incident(
        "WARN", "Consulta lenta pedidoId={n}", (12, 18, 25, 14, 9), None, "o.tienda.OrderRepository"
    ),
    Incident(
        "WARN", "Stock insuficiente pedidoId={n}", (6, 7, 5, 8, 6), None, "o.tienda.StockService"
    ),
    Incident(
        "ERROR",
        "Conexion con Redis perdida",
        (5, 3, 0, 0, 0),
        "io.lettuce.core.RedisConnectionException: Connection refused",
        "o.tienda.CacheConfig",
    ),
    Incident(
        "ERROR",
        "Error calculando descuento pedidoId={n}",
        (0, 0, 0, 7, 3),
        "java.lang.NullPointerException: descuento es null",
        "o.tienda.DiscountService",
    ),
    Incident(
        "ERROR",
        "Pasarela de pagos no disponible",
        (1, 0, 2, 0, 1),
        "org.springframework.web.client.ResourceAccessException: Read timed out",
        "o.tienda.PaymentClient",
    ),
)
SPRING_INFO = (
    "Pedido {n} creado",
    "Pedido {n} confirmado",
    "Reserva de stock completada para pedido {n}",
    "Sincronizacion de catalogo finalizada",
)


def _spring(rng: random.Random, run: int, day: int) -> bytes:
    lines: list[str] = []
    entries = _schedule(rng, SPRING_INCIDENTS, run, 220 + 25 * run)
    for instant, entry in zip(_instants(rng, day, len(entries)), entries, strict=True):
        stamp = instant.strftime("%Y-%m-%dT%H:%M:%S.") + f"{instant.microsecond // 1000:03d}Z"
        thread = f"http-nio-8080-exec-{rng.randint(1, 8)}"
        if entry is None:
            message, level, logger = (
                _numbered(rng, rng.choice(SPRING_INFO)),
                "INFO",
                "o.tienda.OrderService",
            )
        else:
            message, level, logger = _numbered(rng, entry.message), entry.level, entry.logger
        lines.append(f"{stamp} {level} 4242 --- [tienda-pedidos] [{thread}] {logger} : {message}")
        if entry is not None and entry.exception:
            lines += [
                entry.exception,
                f"    at {logger}.handle({logger.rsplit('.', 1)[-1]}.java:{rng.randint(40, 300)})",
            ]
    return ("\n".join(lines) + "\n").encode()


PAYMENT_INCIDENTS = (
    Incident("WARN", "Reintento de cobro pedidoId={n}", (10, 14, 22, 30), None, "pagos.cobros"),
    Incident(
        "ERROR",
        "Tarjeta rechazada por el emisor",
        (8, 9, 7, 8),
        "PaymentDeclinedError",
        "pagos.cobros",
    ),
    Incident(
        "ERROR",
        "Timeout llamando al banco adquirente",
        (2, 6, 11, 0),
        "UpstreamTimeoutError",
        "pagos.banco",
    ),
    Incident(
        "CRITICAL", "Firma del webhook invalida", (0, 0, 2, 0), "SignatureError", "pagos.webhooks"
    ),
    Incident(
        "WARN", "Certificado del banco caduca en menos de 30 dias", (0, 1, 1, 1), None, "pagos.tls"
    ),
)


def _payments(rng: random.Random, run: int, day: int) -> bytes:
    lines: list[str] = []
    entries = _schedule(rng, PAYMENT_INCIDENTS, run, 180 + 20 * run)
    for instant, entry in zip(_instants(rng, day, len(entries)), entries, strict=True):
        record: dict[str, str] = {"timestamp": instant.strftime("%Y-%m-%dT%H:%M:%SZ")}
        if entry is None:
            record |= {
                "level": "INFO",
                "message": _numbered(rng, "Cobro {n} autorizado"),
                "logger": "pagos.cobros",
            }
        else:
            record |= {
                "level": entry.level,
                "message": _numbered(rng, entry.message),
                "logger": entry.logger,
            }
            if entry.exception:
                record["exception_type"] = entry.exception
        lines.append(json.dumps(record, ensure_ascii=False))
    return ("\n".join(lines) + "\n").encode()


ROUTES = ("/", "/productos", "/productos/{n}", "/carrito", "/checkout", "/api/pedidos", "/login")
WEB_ERRORS = (
    ("GET", "/productos/antiguo", 404, (14, 10, 6, 2)),
    ("POST", "/checkout", 502, (1, 3, 9, 2)),
    ("GET", "/api/pedidos", 500, (5, 4, 0, 0)),
    ("POST", "/login", 429, (0, 6, 8, 12)),
    ("GET", "/wp-admin", 404, (3, 5, 4, 6)),
    ("GET", "/api/recomendaciones", 503, (0, 0, 0, 5)),
)


def _web(rng: random.Random, run: int, day: int) -> bytes:
    requests: list[tuple[str, str, int]] = []
    for method, path, status, counts in WEB_ERRORS:
        requests += [(method, path, status)] * counts[run]
    for _ in range(320 + 30 * run):
        path = rng.choice(ROUTES).replace("{n}", str(rng.randint(1, 400)))
        status = rng.choices((200, 200, 200, 304, 301), k=1)[0]
        requests.append(("POST" if path == "/checkout" else "GET", path, status))
    rng.shuffle(requests)
    lines = []
    months = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
    for instant, (method, path, status) in zip(
        _instants(rng, day, len(requests)), requests, strict=True
    ):
        # Mes en ingles fijo: strftime("%b") dependeria del locale del equipo.
        stamp = f"{instant:%d}/{months[instant.month - 1]}/{instant:%Y:%H:%M:%S} +0000"
        size = rng.randint(120, 9000) if status < 400 else rng.randint(4, 300)
        address = f"198.51.100.{rng.randint(1, 254)}"
        request = f'"{method} {path} HTTP/1.1" {status} {size}'
        lines.append(f'{address} - - [{stamp}] {request} "-" "DemoBrowser/1.0"')
    return ("\n".join(lines) + "\n").encode()


BATCH_INCIDENTS = (
    Incident(
        "ERROR",
        "Importe negativo en factura",
        (3, 1, 0),
        "ValueError: el importe no puede ser negativo",
        "facturas.validacion",
    ),
    Incident(
        "WARN",
        "Cliente sin NIF, factura pendiente de revision",
        (9, 7, 4),
        None,
        "facturas.clientes",
    ),
    Incident(
        "ERROR",
        "No se pudo generar el PDF de la factura",
        (0, 2, 5),
        "OSError: disco lleno",
        "facturas.pdf",
    ),
    Incident(
        "CRITICAL",
        "Lote abortado por error de base de datos",
        (0, 0, 1),
        "RuntimeError: conexion cerrada",
        "facturas.lote",
    ),
)


def _batch(rng: random.Random, run: int, day: int) -> bytes:
    lines: list[str] = []
    entries = _schedule(rng, BATCH_INCIDENTS, run, 140 + 30 * run)
    for instant, entry in zip(_instants(rng, day, len(entries)), entries, strict=True):
        stamp = instant.strftime("%Y-%m-%d %H:%M:%S,") + f"{instant.microsecond // 1000:03d}"
        if entry is None:
            lines.append(
                f"{stamp} - facturas.lote - INFO - {_numbered(rng, 'Factura {n} emitida')}"
            )
            continue
        lines.append(f"{stamp} - {entry.logger} - {entry.level} - {_numbered(rng, entry.message)}")
        if entry.exception:
            module = entry.logger.rsplit(".", 1)[-1]
            lines += [
                "Traceback (most recent call last):",
                f'  File "/srv/facturas/{module}.py", line {rng.randint(10, 200)}, in procesar',
                "    raise_error()",
                entry.exception,
            ]
    return ("\n".join(lines) + "\n").encode()


APPLICATIONS: tuple[tuple[str, str, int, Callable[[random.Random, int, int], bytes], int], ...] = (
    ("tienda-pedidos", "log", 5, _spring, 0),
    ("pasarela-pagos", "jsonl", 4, _payments, 1),
    ("web-publica", "log", 4, _web, 1),
    ("batch-facturas", "log", 3, _batch, 0),
)


def build_demo_runs(seed: int = 2026) -> list[DemoRun]:
    """Ejecuciones en orden cronologico; mismo resultado para la misma semilla."""
    runs: list[DemoRun] = []
    for application, extension, total, generate, first_day in APPLICATIONS:
        rng = random.Random(f"{seed}-{application}")
        for run in range(total):
            day = first_day + (run * 2 if application == "batch-facturas" else run)
            date = (FIRST_DAY + timedelta(days=day)).strftime("%Y%m%d")
            runs.append(
                DemoRun(
                    application=application,
                    filename=f"{application}-{date}.{extension}",
                    content=generate(rng, run, day),
                    day=day,
                    context=CONTEXT
                    if application == "tienda-pedidos" and run == total - 1
                    else None,
                )
            )
    return sorted(runs, key=lambda item: (item.day, item.application))


def _login(client: httpx.Client, origin: str, username: str | None) -> dict[str, str]:
    session = client.get("/api/v1/auth/session").raise_for_status().json()
    if not session.get("enabled"):
        return {}
    if username is None:
        raise SystemExit("La API tiene cuentas activadas: indica --username.")
    password = getpass.getpass(f"Contraseña de {username}: ")
    response = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
        headers={"Origin": origin},
    )
    if response.status_code != 200:
        raise SystemExit("No se pudo iniciar sesion con esas credenciales.")
    return {"Origin": origin, "X-CSRF-Token": response.json()["csrf_token"]}


def upload(runs: list[DemoRun], api: str, username: str | None) -> None:
    origin = api.rstrip("/")
    with httpx.Client(base_url=origin, timeout=60) as client:
        headers = _login(client, origin, username)
        for run in runs:
            files: dict[str, tuple[str, bytes]] = {"log_file": (run.filename, run.content)}
            if run.context:
                files["context_file"] = (f"{run.application}.md", run.context.encode())
            response = client.post(
                ANALYSES, files=files, data={"application": run.application}, headers=headers
            )
            if response.status_code != 201:
                code = response.json().get("error", {}).get("code", response.status_code)
                raise SystemExit(f"{run.filename}: la API respondio {code}.")
            body = response.json()
            print(
                f"{run.filename:<34} {body['format']:<14} "
                f"{body['statistics']['total_events']:>4} eventos  "
                f"{body['statistics']['unique_issue_groups']:>2} grupos"
            )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--api", default="http://127.0.0.1:8000", help="URL base del backend")
    parser.add_argument("--username", help="Cuenta destino si AUTH_ENABLED=true")
    parser.add_argument("--write-dir", type=Path, help="Guardar tambien los logs generados")
    parser.add_argument("--no-upload", action="store_true", help="Solo generar archivos")
    args = parser.parse_args()
    runs = build_demo_runs()
    if args.write_dir:
        args.write_dir.mkdir(parents=True, exist_ok=True)
        for run in runs:
            (args.write_dir / run.filename).write_bytes(run.content)
        print(f"{len(runs)} logs escritos en {args.write_dir}")
    if not args.no_upload:
        try:
            upload(runs, args.api, args.username)
        except httpx.HTTPError:
            sys.exit(f"No se pudo conectar con la API en {args.api}.")
        print(f"{len(runs)} analisis de demostracion cargados.")


if __name__ == "__main__":
    main()
