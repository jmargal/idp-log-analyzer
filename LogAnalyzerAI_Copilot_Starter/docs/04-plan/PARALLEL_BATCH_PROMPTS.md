# Órdenes listas para delegación paralela (tras cumplir dependencias)

Estas tareas están preparadas **para copiarlas por separado** a distintas sesiones de Copilot, idealmente en Git worktrees independientes. **NO** se deben iniciar antes de que estén satisfechas las dependencias y congeladas las interfaces. No se debe reemplazar un `<valor>` por información inventada.

## Batch B — cuatro parsers (M1, después de C1/C2)

Cada agente debe leer `parser-development/SKILL.md`, el contrato de eventos/parsers ya implementado y [TEST_DATA_MATRIX](../05-calidad/TEST_DATA_MATRIX.md). Prohibido editar `app/domain`, `parsers/base.py`, `parsers/detector.py`, routes, db y archivos de los otros tres agentes.

### B1 — Spring Boot

```text
TASK-ID T06. BASE <commit-C1-C2>. Implementa solo parser SPRING_BOOT de logs textuales documentados con encabezado, fecha, severidad, logger y excepciones Java multilínea. Respeta RB-012,013,014,016,017,019,020,021. Trabaja únicamente en app/parsers/spring_boot.py, tests/unit/parsers/test_spring_boot.py y fixtures Spring propias. Reutiliza NormalizedLogEvent y ParserProtocol congelados. Crea 5+ pruebas incluyendo ERROR con stack trace, huérfanas y timestamp sin zona. No SQL, FastAPI ni IA. Ejecuta pytest del archivo y ruff; entrega handoff con resultados.
```

### B2 — Python logging

```text
TASK-ID T07. BASE <commit-C1-C2>. Implementa solo parser PYTHON_LOGGING del formato concreto YYYY-MM-DD HH:MM:SS,mmm - logger - LEVEL - message, con traceback multilínea y severidades normalizadas. Respeta RB-012..022 aplicables. Trabaja únicamente en app/parsers/python_logging.py, tests/unit/parsers/test_python_logging.py y fixtures Python propias. No prometer soporte a todos los Formatter. Testea tracebacks, línea huérfana, fecha naive y niveles WARN/WARNING/CRITICAL. No toques contrato común, ORM ni API. Ejecuta tests/lint y entrega handoff.
```

### B3 — Nginx combined

```text
TASK-ID T08. BASE <commit-C1-C2>. Implementa solo parser NGINX_ACCESS para combined, extrayendo fecha con offset, método, path sin query sensible, status y nivel INFO(1xx–3xx)/WARN(4xx)/ERROR(5xx). Trabaja únicamente en app/parsers/nginx_access.py, tests/unit/parsers/test_nginx_access.py y fixtures Nginx. Prueba 200/301/404/500/503, timestamp con +0100, user-agent con espacios/guiones, path y query sensible. No parser de error_log Nginx. No edites otros parsers/ORM/API. Ejecuta tests/lint y entrega handoff.
```

### B4 — JSON Lines

```text
TASK-ID T09. BASE <commit-C1-C2>. Implementa solo parser JSON_LINES, un objeto JSON por línea no vacía, aliases documentados (timestamp/time, level/severity, message/msg), evento válido sin campos opcionales y warning por línea corrupta. Trabaja únicamente en app/parsers/json_lines.py, tests/unit/parsers/test_json_lines.py y fixtures JSON Lines. Prueba 2 válidas + 1 inválida, nivel desconocido, timestamp inválido/ausente y línea no objeto. No edites detector común, ORM o API. Ejecuta tests/lint y entrega handoff.
```

**Integración posterior:** el orquestador revisa cada worktree, une uno por vez, crea/ajusta `detector.py` y tests cruzados sin que las cuatro sesiones toquen simultáneamente el registro común.

## Batch C — motor, seguridad y SQLite (M2, después de C3/C4)

### C1 — Estadísticas y grouping

```text
TASK-ID T12+T13. Implementa grouping y statistics puros sobre NormalizedLogEvent ya aceptado, evitando números que borren códigos 401/500, usando fingerprint versionado y reglas RB-024..036. Propiedad: app/services/grouping.py, app/services/statistics.py, tests/unit correspondientes. Sin SQL ni HTTP. Test invariantes sum(occurrences)==issue_events y sum(severities)==total_events, sin mezclar timestamps naive/aware.
```

### C2 — Sanitización y validación

```text
TASK-ID T14+T15. Implementa módulo seguridad para subir log ≤2 MiB y MD ≤20 KiB, extensión/UTF-8/BOM/sin lectura ilimitada, limpieza de path/query y redacción de email, IP, tokens, password, Authorization. Propiedad: app/security/* y tests/security propios. No ORM, clientes IA ni routers. Usa datos sintéticos adversos; reconoce límites de la anonimización.
```

### C3 — SQLAlchemy/Alembic

```text
TASK-ID T16+T17. Implementa las siete tablas SQLite contractuales con SQLAlchemy 2.x, migración Alembic, índices/restricciones/FKs ON por conexión, repositorios básicos y tests de cascada/rollback. Propiedad exclusiva: app/db/*, alembic/* y tests/integration/db propios. Reproduce diseño de ESQUEMA_SQL_REFERENCIA.md; NO crees una tabla de eventos crudos. No edites parser/rutas ni cambia el contrato C4.
```

**Integración posterior:** una única sesión implementa `analysis_service.py` y conecta ingestión→parser→stats→sanitización→persistencia con transacción.

## Batch D — IA y API (M4, después de M3, C5)

### D1 — proveedor IA

```text
TASK-ID T25+T26. Implementa app/ai/* y tests unitarios aislados: fake de proveedor, payload con evidencias saneadas y Markdown opcional, respuesta Pydantic, sin herramientas ni requests externos en tests, timeout/errores seguros. No toques app/api, app/db ni modelos compartidos. Respeta contratos C5 y DiagnosisDTO; validador rechaza group_ids ajenos.
```

### D2 — diagnóstico y estados en DB (solo si archivos no se solapan)

```text
TASK-ID T27. Implementa persistencia/estado/cache de ai_diagnoses bajo ownership explícito (repositorio dedicado y tests) sin tocar archivos de D1. Semántica: NOT_REQUESTED implícito, IN_PROGRESS, COMPLETED, FAILED; force/caché y 409 ante concurrencia. No cambies la ruta HTTP. Ejecuta tests de estado. El integrador conectará después POST /diagnose.
```

## Batch E — revisiones independientes read-only (M5)

### Correctitud funcional

```text
Usa QA Contract Reviewer en modo solo lectura. Compara implementación con RB/7 tablas/7 endpoints/DTOs; identifica defectos reproducibles, tests faltantes y cambios de contrato inadvertidos. No cambies ningún archivo; devuélveme riesgos ordenados y reproducciones.
```

### Privacidad y seguridad

```text
Usa Security Privacy Reviewer en modo solo lectura. Inspecciona límites de subida, sanitización, SSRF, secretos en BD/logging, inyección en Markdown/log y cliente IA; entrega hallazgos por severidad y pruebas recomendadas. No edites código ni envíes datos a red.
```

## Gate de integración de lote

Cada worktree debe estar basado en un commit común y entregar archivos permitidos, tests reales, riesgos, commit y handoff. Integrar una rama por vez, ejecutar tests de la rama integrada y documentar cualquier cambio en contratos antes del siguiente merge. Si VS Code no habilita sesiones paralelas/worktrees, ejecutar estas órdenes **en secuencia** en la misma carpeta.
