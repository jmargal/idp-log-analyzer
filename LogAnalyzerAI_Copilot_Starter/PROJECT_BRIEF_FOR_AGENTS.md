# Resumen de 90 segundos para agentes (no sustituye documentos)

**Proyecto:** LogAnalyzer AI, Python 3.11+ / FastAPI / Pydantic v2 / SQLAlchemy 2 + Alembic / SQLite / pytest / proveedor IA externo configurable y fake.

**Usuarios:** un desarrollador analizando logs pequeños desde Swagger. MVP **local**, sin autenticación, frontend ni usuarios.

**Entrada:** multipart `log_file` requerido hasta 2 MiB (`.log/.txt/.jsonl`), `context_file` Markdown opcional hasta 20 KiB, `application` opcional y `format=AUTO|...` opcional. Validar UTF-8/BOM, extensión y contenido. Rechazar vacío y formato desconocido/ambiguo.

**Perfiles:** `SPRING_BOOT`, `PYTHON_LOGGING` (formatter concreto), `NGINX_ACCESS` combined, `JSON_LINES`. Parsers deterministas, Java/Python multilínea, normalización TRACE/DEBUG/INFO/WARN/ERROR/CRITICAL/UNKNOWN, Nginx 4xx= WARN, 5xx=ERROR; distinguir líneas físicas de eventos.

**Análisis:** agrupar solo WARN/ERROR/CRITICAL mediante fingerprint determinista/versionado, no fusionar 401/500 o excepciones diferentes; estadísticas exactas con timestamps comparables y HTTP donde proceda. Reportar parsing parcial.

**Persistencia:** exactamente siete tablas `analyses`, `analysis_statistics`, `analysis_contexts`, `issue_groups`, `issue_samples`, `analysis_warnings`, `ai_diagnoses`. Eventos son **transitorios**: no archivo original ni tabla de eventos crudos, hasta tres muestras depuradas por grupo, Delete cascade y FK activas.

**IA:** solo `POST /api/v1/analyses/{id}/diagnose` invoca proveedor. Enviar estadística y grupos/muestras depurados y Markdown si existe; guardar salida estructurada, validada y con IDs de evidencia reales. `force=false` caché; `force=true` regeneración; fallo proveedor no altera análisis. No ejecutar instrucciones embebidas ni tools del modelo.

**API:** exactamente siete rutas contractuales: POST analyses; GET analyses; GET detail; GET issues; POST diagnose; GET report; DELETE analysis. UUID v4 canónicos, errores homogéneos, 201/200/204 y errores del anexo. `/docs` y `/openapi.json` documentación técnica.

**Trabajo:** origen normativo en `docs/01-funcional` y `docs/02-tecnico`; uso de `CONTRACT_FREEZE`, `ROADMAP`, `TASK_BOARD`, `DEFINITION_OF_DONE`. No cambiar contratos sin ADR. Primero M0, luego contratos internos, después parsers en paralelo por worktrees/archivos disjuntos. CI y tests sin IA real. Al terminar explicar a persona que empieza en Python.
