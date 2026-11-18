# Estrategia de calidad y pruebas para LogAnalyzer AI

**Objetivo:** verificar que el comportamiento observable cumple las RB del documento funcional y los contratos DTO/API del anexo técnico, sin depender de red, credenciales o proveedores de pago. `pytest` es el runner principal; fixtures de tests son **sintéticas**.

## Pirámide de tests

1. **Unitarios (mayoría):** validadores y sanitizadores, detector, cada parser, normalizador, huella de grupo, conteos, timeline, clasificación HTTP, mapper de evidencias, validator del DiagnosisDTO.
2. **Integración local:** SQLite temporal y FK activas; Alembic en BD vacía; repositorios/transacciones; FastAPI TestClient o HTTPX ASGI; upload multipart, paginación y borrado en cascada.
3. **Contratos:** `/openapi.json` y siete rutas; schema/snapshots estables de respuestas y errores. Tests de invariantes y referencias de IDs.
4. **E2E offline:** subida de archivos sintéticos de las cuatro familias + Markdown opcional → estado completo → consulta de incidencias/reporte → diagnóstico fake → borrado.
5. **Smoke manual:** ejecutar servidor local y probar Swagger; una llamada real de IA solo **opcional y aprobada** con cuenta configurada, no incluida en CI.

## Tests imprescindibles por dominio

### Recepción y detección (RB-001..011)

- Falta `log_file`, subir dos archivos cuando contrato solo admite uno, extensión no válida, UTF-8/BOM correcto, bytes binarios, archivo vacío/solo espacios.
- Tamaño exacto en límite (2.097.152 bytes) y un byte por encima; para `.md` 20.480 y 20.481 bytes.
- `AUTO` correcto para cuatro muestras, `AUTO` ambiguo/no reconocido → error claro sin persistencia.
- Formato explícito incorrecto no activa fallback al parser de otro perfil.
- Archivo repetido dos veces genera dos UUID distintos.

### Parsing (RB-012..023)

- Spring Boot con `ERROR` y stack trace de 4 líneas → **un solo evento**.
- Python con traceback de varias líneas → **un solo evento**.
- Nginx combined 2xx/3xx/4xx/5xx → INFO/WARN/ERROR del proyecto.
- JSON Lines con aliases `time`/`timestamp`, `level`/`severity`, `message`/`msg`; línea malformada genera warning sin truncar eventos válidos.
- Línea huérfana antes del primer encabezado cuenta en `unparsed_lines` sin crear evento.
- Parser no inventa timezone si faltaba en fuente; temporal_quality MIXED/NONE donde corresponda.
- Validar `line_start`/`line_end` en excepciones multilínea.

### Agrupación/estadística (RB-024..036)

- WARN/ERROR/CRITICAL agrupables; DEBUG/INFO/UNKNOWN no aparecen en issue_groups.
- UUIDs y campos volátiles conocidos se normalizan; números HTTP/status diferentes **no se mezclan**.
- Dos incidencias con excepción distinta no se fusionan pese a compartir texto `timeout`.
- `sum(severity_counts) == total_events`; `sum(occurrences) == issue_events`.
- Primer/último timestamp solo cuando sean comparables; `null` donde no lo son.
- Máximo 3 muestras depuradas por grupo y los recuentos no dependen de número de muestras.
- Para Nginx, método+ruta normalizada+status discriminan grupos.

### Markdown opcional (RB-037..044)

- Sin contexto: subida y diagnóstico funcionan.
- Contexto válido: persiste únicamente versión saneada y `used_context=true` en diagnóstico.
- Markdown inválido: rechazo completo sin persistencia parcial.
- Texto con enlace URL externo o pseudo-HTML no provoca descargas/ejecución.
- Mismos logs con/sin Markdown: **stats y groups idénticos** para mismo parser/fingerprint.

### IA (RB-045.. y anexo)

- `POST /analyses` no realiza llamada a `AIProvider` (mock que falla si se llama).
- Diagnóstico sin grupos → `INSUFFICIENT_EVIDENCE`, sin alucinación de causa raíz.
- Validador rechaza IDs de grupos inexistentes, mal tipados o de otro análisis.
- `force=false` recupera caché sin invocar proveedor; `force=true` hace nueva llamada autorizada.
- Diagnóstico concurrente → 409, no dos llamadas simultáneas.
- Timeout, proveedor sin credenciales, cuota, JSON inválido → errores HTTP uniformes; estadísticas quedan accesibles.
- Prompt injection en log/Markdown no altera instrucciones ni activa herramientas.

### Persistencia/API

- Crear transacción con todas las ramas y `analysis_statistics` obligatorio; forzar fallo en inserción intermedia → rollback completo.
- SQLite activa `PRAGMA foreign_keys` en **cada conexión**; borrar análisis elimina 6 ramas dependientes.
- Listado y grupos paginados, filtros válidos, entrada inválida, página posterior al último elemento → 200 con `items=[]`.
- Todos los IDs públicos son UUID v4 y los tiempos de API llevan `Z` cuando son operativos.
- `422` para UUID inválido, `404` no existente, `409` conflicto, `413` payload, `415` no admitido, `502/503/504` para proveedor IA según anexo.
- En errores no hay passwords, API keys, excepción cruda ni ruta local.

## Tácticas de fixture

- Guardar fixtures pequeñas bajo `tests/fixtures/` cuando exista el proyecto. Usar nombres explícitos `spring_stacktrace.log`, `python_traceback.log`, `nginx_combined.log`, `json_lines_partial.jsonl`, `context_valid.md`, `context_injection.md`.
- Acompañar cada fixture de tabla de **oráculo** en [TEST_DATA_MATRIX](TEST_DATA_MATRIX.md) con número de líneas, eventos, grupos, severidades y warnings exactos.
- Los tests nunca deben comparar textos completos de salida de un LLM real. El fake debe devolver respuestas predecibles.
- Configurar `tmp_path` de pytest, SQLite temporal y monkeypatch de cliente IA. Nunca utilizar base de datos personal del desarrollador.

## Calidad estática y automatización

Recomendación de comandos una vez que M0 configure las dependencias:

```bash
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m mypy app  # solo si M0 lo activa y configura
```

No afirmar que estos comandos pasan antes de ejecutar el proyecto real. Si una herramienta no existe, informar "no configurada" en lugar de declarar éxito.

## Revisión humana por entrega

1. Verificar resultado explícito contra las RB/DTO.
2. Inspeccionar el diff y comprobar rutas permitidas del agente.
3. Comprobar que se generan advertencias cuando la cobertura de parsing es parcial.
4. Confirmar que las pruebas no dependen de IA externa ni se han creado datos sensibles.
5. Verificar que el agente no ha eliminado tests para pasar el pipeline.
