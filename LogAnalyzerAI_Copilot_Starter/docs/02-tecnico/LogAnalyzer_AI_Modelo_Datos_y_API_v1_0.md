# LogAnalyzer AI

## Anexo técnico A+B — Modelo de datos y contrato REST API v1.0

**Fecha de especificación:** 28 de octubre de 2026  
**Estado:** Diseño técnico propuesto; pendiente de implementación y validación mediante pruebas  
**Documento de referencia:** LogAnalyzer AI — Documento funcional v1.1  
**Destinatarios:** Desarrolladores backend, revisores técnicos y agente GitHub Copilot en VS Code  
**Alcance:** Persistencia SQLite, modelo de eventos normalizados, siete endpoints de la API v1 y contrato del diagnóstico de IA.

> **Importante:** este documento es una **especificación de diseño**, no una descripción de software ya implementado. Las estructuras, ejemplos y respuestas son normativos para el MVP salvo los fragmentos expresamente identificados como ilustrativos. El documento funcional establece el **qué**; este anexo define el **cómo se representa y se expone**. En caso de discrepancia, debe resolverse antes de implementar, no asumir que ambos contratos son compatibles.

---

# 0. Resumen técnico y decisiones principales

LogAnalyzer AI recibirá un archivo de logs y, opcionalmente, un Markdown con información sobre la aplicación. Normalizará los eventos utilizando parsers deterministas, generará estadísticas y grupos de incidencias, guardará exclusivamente resultados depurados y permitirá solicitar un diagnóstico de IA independiente. La API se ejecutará en un entorno local de confianza, sin autenticación en el MVP.

| Decisión | Contrato seleccionado para el MVP |
|---|---|
| Estilo de API | REST, prefijo `/api/v1`, intercambio JSON excepto subida multipart |
| Framework y validación | Python 3.11+, FastAPI, Pydantic v2 |
| Persistencia | SQLite, SQLAlchemy 2.x y migraciones Alembic |
| Unidad de análisis | Exactamente un archivo de logs; cero o un Markdown por análisis |
| Identificadores públicos | UUID v4 canónico en minúsculas |
| Formatos | `SPRING_BOOT`, `PYTHON_LOGGING`, `NGINX_ACCESS`, `JSON_LINES` |
| Detección | `AUTO` por defecto; el valor explícito tiene prioridad |
| Archivo original | Se procesa temporalmente y **no se almacena** después |
| Eventos individuales | Objetos transitorios en Python; **no existe tabla de eventos** en el MVP |
| Datos persistentes | Metadatos, estadísticas, contexto depurado, grupos, muestras depuradas, advertencias y diagnóstico |
| Diagnóstico | Solo mediante `POST /diagnose`, nunca durante la subida |
| Ejecución inicial | Síncrona con límites de entrada y tiempos configurables |
| Tamaños | Logs ≤ 2 MiB (2.097.152 bytes); contexto ≤ 20 KiB (20.480 bytes) |
| Consultas | Paginación por página (`page`, `page_size`), orden estable |
| Eliminación | `DELETE` físico con cascada transaccional |
| Garantías | Los resultados medidos no cambian al generar/regenerar IA |

**Convenciones de redacción.** “DEBE” expresa obligatoriedad, “PUEDE” expresa comportamiento permitido y “RECOMENDADO” expresa una elección técnica preferente. Los ejemplos usan datos sintéticos; no representan un análisis real.

---

# PARTE I — MODELO DE DATOS

# 1. Principios de diseño y límites de persistencia

## 1.1. Separación entre procesamiento y almacenamiento

El pipeline admite registros heterogéneos, pero el almacenamiento no debe convertirse en una copia de los logs. La entidad **`NormalizedLogEvent`** solo existe durante el procesamiento. Sus datos alimentan los agregados y los grupos; se persisten únicamente pequeñas muestras depuradas asociadas a grupos, y no la colección completa de eventos. Esta elección reduce el riesgo de retener datos sensibles, el tamaño de la base de datos y el alcance del proyecto.

**Consecuencia funcional:** tras guardar el análisis, la API puede mostrar estadísticas, grupos y muestras, pero **no puede reconstruir el archivo original ni listar todos los eventos**. Si se requiere un explorador de eventos completo en el futuro, habrá que revisar la política de retención y el modelo.

## 1.2. Agregados frente a datos de detalle

Se proponen siete tablas principales:

1. `analyses`: identidad, entrada, estado final y metadatos del archivo.
2. `analysis_statistics`: fotografía agregada, conteos, métricas temporales/HTTP y versión del esquema de estadísticas.
3. `analysis_contexts`: documento Markdown opcional ya depurado, con hash de la versión depurada.
4. `issue_groups`: incidencias equivalentes y atributos que explican su agrupación.
5. `issue_samples`: hasta tres muestras depuradas por grupo, con referencias a líneas.
6. `analysis_warnings`: limitaciones del análisis y problemas de parsing comunicables al usuario.
7. `ai_diagnoses`: estado y diagnóstico IA, en su caso, junto a metadatos mínimos del proveedor.

**No se crearán** tablas de `users`, `roles`, `applications`, `raw_files`, `log_events`, `jobs` ni `diagnosis_history` en la primera versión. La aplicación indicada en la subida es una etiqueta de texto, no una entidad maestra.

## 1.3. Principios de integridad

- Un `analysis` guardado como completo siempre tiene exactamente una fila `analysis_statistics`.
- Un análisis tiene **cero o un** contexto y **cero o un** diagnóstico vigente.
- Un análisis puede tener de cero a muchos grupos y advertencias.
- Un grupo tiene entre cero y tres muestras depuradas; nunca más de tres.
- Ninguna muestra existe sin su grupo; ningún grupo existe sin análisis.
- Una eliminación debe borrar todas las dependencias en una única transacción.
- Las cifras consolidadas deben corresponderse con los eventos reconocidos, **no con las líneas físicas**.
- El análisis ya guardado es inmutable salvo su diagnóstico IA y, si corresponde, metadatos técnicos estrictamente asociados a este.

# 2. Modelo conceptual, entidades y relaciones

## 2.1. Diagrama entidad-relación

```mermaid
 erDiagram
   ANALYSES ||--|| ANALYSIS_STATISTICS : "1 a 1"
   ANALYSES ||--o| ANALYSIS_CONTEXTS : "0 a 1"
   ANALYSES ||--o{ ISSUE_GROUPS : "0 a N"
   ISSUE_GROUPS ||--o{ ISSUE_SAMPLES : "0 a 3"
   ANALYSES ||--o{ ANALYSIS_WARNINGS : "0 a N"
   ANALYSES ||--o| AI_DIAGNOSES : "0 a 1"
   ANALYSES {
     uuid id PK
     string original_filename
     string detected_format
     string status
     datetime created_at
   }
   ANALYSIS_STATISTICS {
     uuid analysis_id PK,FK
     int total_lines
     int total_events
     json severity_counts_json
   }
   ANALYSIS_CONTEXTS {
     uuid analysis_id PK,FK
     string original_filename
     text sanitized_markdown
   }
   ISSUE_GROUPS {
     uuid id PK
     uuid analysis_id FK
     string fingerprint
     int occurrences
   }
   ISSUE_SAMPLES {
     uuid id PK
     uuid issue_group_id FK
     int sample_order
     text sanitized_excerpt
   }
   ANALYSIS_WARNINGS {
     uuid id PK
     uuid analysis_id FK
     string code
     int affected_lines
   }
   AI_DIAGNOSES {
     uuid analysis_id PK,FK
     string status
     json result_json
     datetime generated_at
   }
```

La cardinalidad indicada “0 a 3” para `issue_samples` se controlará a nivel de servicio y tests; una restricción `sample_order BETWEEN 1 AND 3` y `UNIQUE(issue_group_id, sample_order)` evita órdenes imposibles y duplicados, aunque no impide por sí sola saltos en la secuencia.

## 2.2. Relación con el ciclo de vida

**Creación válida:** lectura y validación → parser → cálculos → depuración → transacción de guardado de `analyses`, `analysis_statistics`, contexto, grupos, muestras y advertencias → `201 Created`.

**Creación inválida:** rechazo sin crear análisis completo ni guardar el archivo original.

**Diagnóstico:** después de existir el análisis, `POST /diagnose` crea/actualiza `ai_diagnoses` sin modificar las estadísticas o los grupos.

**Eliminación:** `DELETE /analyses/{id}` elimina `analyses` y las seis ramas dependientes mediante relaciones en cascada.

# 3. Diccionario de entidades persistentes

## 3.1. `analyses` — Cabecera del análisis

| Columna | SQLite / ORM | Nulo | Restricciones y significado |
|---|---|---|---|
| `id` | `TEXT` / UUID-string | No | PK; UUID v4 canónico, generado por la API |
| `application_name` | `TEXT` | Sí | Etiqueta opcional; 1–120 caracteres tras trim |
| `original_filename` | `TEXT` | No | Solo nombre base seguro; 1–255 caracteres, no ruta local |
| `original_sha256` | `TEXT` | No | 64 hex; hash del archivo recibido, **no único** |
| `file_size_bytes` | `INTEGER` | No | `1..2097152` |
| `requested_format` | `TEXT` | No | `AUTO` o uno de los cuatro formatos |
| `detected_format` | `TEXT` | No | Perfil efectivo confirmado |
| `processing_status` | `TEXT` | No | `COMPLETED` / `COMPLETED_WITH_WARNINGS` |
| `parser_version` | `TEXT` | No | Versión del conjunto de reglas utilizado, p. ej. `1.0.0` |
| `created_at` | `TEXT` | No | Fecha UTC ISO 8601, terminada en `Z` |
| `completed_at` | `TEXT` | No | Fecha UTC de finalización |

**Criterios:** `original_sha256` facilita auditoría y comparación voluntaria; no impide analizar dos veces el mismo archivo. No se guardan rutas absolutas, datos de red del remitente ni contenido original. Un análisis erróneo durante la subida no crea un registro con estado `FAILED`: en el MVP la operación es síncrona y atómica; solo los análisis terminados son persistidos. Los estados de transición internos no forman parte del contrato público.

## 3.2. `analysis_statistics` — Estadísticas agregadas

| Columna | Tipo | Nulo | Descripción |
|---|---|---|---|
| `analysis_id` | `TEXT` | No | PK y FK única hacia `analyses` |
| `total_lines` | `INTEGER` | No | Líneas físicas originales, incluyendo vacías |
| `total_events` | `INTEGER` | No | Eventos lógicos reconocidos |
| `unparsed_lines` | `INTEGER` | No | Líneas físicas no incorporadas a evento válido |
| `issue_events` | `INTEGER` | No | Eventos con nivel WARN, ERROR o CRITICAL |
| `unique_issue_groups` | `INTEGER` | No | Número de grupos persistidos |
| `severity_counts_json` | `TEXT` JSON | No | Mapa completo de los siete niveles |
| `http_summary_json` | `TEXT` JSON | Sí | Métricas HTTP, solo si aplican |
| `timeline_json` | `TEXT` JSON | Sí | Intervalos de eventos temporalmente comparables |
| `temporal_quality` | `TEXT` | No | `ZONED`, `UNZONED`, `MIXED`, `NONE` |
| `first_event_at` | `TEXT` | Sí | Inicio temporal si comparable |
| `last_event_at` | `TEXT` | Sí | Fin temporal si comparable |
| `stats_schema_version` | `INTEGER` | No | Versión del contrato de estadística, inicial `1` |

**`severity_counts_json`** tendrá siempre las claves `TRACE`, `DEBUG`, `INFO`, `WARN`, `ERROR`, `CRITICAL`, `UNKNOWN`, con enteros ≥ 0, y su suma será igual a `total_events`. **`issue_events` = WARN + ERROR + CRITICAL**. **`unique_issue_groups`** coincide con `COUNT(issue_groups)` para ese análisis.

Ejemplo de `http_summary_json` (o `null` si no aplica):

```json
{
  "total_requests": 1200,
  "status_classes": {"1xx": 0, "2xx": 1083, "3xx": 0, "4xx": 82, "5xx": 35},
  "top_error_routes": [
    {"method": "GET", "path": "/api/pedidos/{id}", "status": 500, "count": 18}
  ]
}
```

Ejemplo de `timeline_json` (o `null` si el tiempo no es comparable):

```json
{
  "bucket_minutes": 15,
  "timezone_mode": "UTC",
  "points": [
    {"start": "2026-10-28T09:00:00Z", "events": 310, "issues": 17},
    {"start": "2026-10-28T09:15:00Z", "events": 290, "issues": 11}
  ]
}
```

**Regla temporal (actualizada por ADR-008):**

| `temporal_quality` | Instantes (`first_event_at`, `last_event_at`, `first_seen`, `last_seen`, `points[].start`) | `timeline.timezone_mode` |
|---|---|---|
| `ZONED` | Normalizados a UTC, ISO 8601 terminado en `Z` | `"UTC"` |
| `UNZONED` | Hora original del log **sin offset ni `Z`** (p. ej. `2026-10-28T09:00:00`); nunca se asume UTC; orden cronológico local dentro del archivo | `"LOCAL"` |
| `MIXED` | `null` (fechas no comparables entre sí) | sin timeline (`null`) |
| `NONE` | `null` | sin timeline (`null`) |

No se infiere nunca una zona horaria. Ejemplo `UNZONED`:

```json
{
  "bucket_minutes": 15,
  "timezone_mode": "LOCAL",
  "points": [
    {"start": "2026-10-28T09:00:00", "events": 42, "issues": 3}
  ]
}
```

## 3.3. `analysis_contexts` — Contexto Markdown opcional

| Columna | Tipo | Nulo | Descripción |
|---|---|---|---|
| `analysis_id` | `TEXT` | No | PK/FK hacia `analyses` |
| `original_filename` | `TEXT` | No | Nombre base `.md`, 1–255 |
| `sanitized_markdown` | `TEXT` | No | Markdown depurado, no vacío |
| `sanitized_sha256` | `TEXT` | No | Hash SHA-256 del contenido almacenado |
| `original_size_bytes` | `INTEGER` | No | Tamaño inicial `1..20480` |
| `sanitizer_version` | `TEXT` | No | Versión de reglas de depuración |
| `created_at` | `TEXT` | No | UTC ISO 8601 |

Se almacena el texto depurado para poder reutilizarlo en futuros diagnósticos del **mismo** análisis. No se descargan referencias externas del Markdown ni se ejecutan bloques de código. No se exponen por API los contenidos íntegros del documento; solo sus metadatos y el indicador `provided`.

## 3.4. `issue_groups` — Incidencias agrupadas

| Columna | Tipo | Nulo | Descripción |
|---|---|---|---|
| `id` | `TEXT` | No | PK UUID v4 |
| `analysis_id` | `TEXT` | No | FK hacia `analyses` |
| `fingerprint` | `TEXT` | No | Huella SHA-256 hex, única **dentro del análisis** |
| `fingerprint_version` | `TEXT` | No | Versión del algoritmo, p. ej. `1.0` |
| `severity` | `TEXT` | No | `WARN`, `ERROR`, `CRITICAL` |
| `normalized_message` | `TEXT` | No | Patrón de mensaje depurado, máximo 1000 caracteres |
| `exception_type` | `TEXT` | Sí | Nombre completo de excepción si el origen lo proporciona; máx. 200 caracteres (ADR-013) |
| `logger` | `TEXT` | Sí | Origen lógico del mensaje, máx. 255 |
| `http_method` | `TEXT` | Sí | Método cuando exista |
| `http_path` | `TEXT` | Sí | Ruta normalizada y sin query, máx. 500 |
| `http_status` | `INTEGER` | Sí | Código HTTP 100–599 |
| `occurrences` | `INTEGER` | No | Recuento positivo de eventos equivalentes |
| `first_seen` | `TEXT` | Sí | Primera fecha comparable en el grupo |
| `last_seen` | `TEXT` | Sí | Última fecha comparable en el grupo |
| `created_at` | `TEXT` | No | UTC ISO 8601 |

`UNIQUE(analysis_id, fingerprint)` obliga a consolidar cada huella una sola vez por archivo. **No reutilizar `group_id` entre análisis** aunque las huellas coincidan. Los timestamps se dejan `null` si el grupo contiene fechas de naturaleza incompatible o no interpretables.

### Algoritmo normativo de huella — versión 1.0

1. Construir una clave a partir de `detected_format`, `severity`, `exception_type`, `normalized_message` y atributos discriminantes presentes (`logger`, método, ruta, estado HTTP).
2. Sustituir solo patrones volátiles conocidos: UUID, identificadores declarados como variables (`pedidoId=...`) y segmentos de ruta identificados inequívocamente como parámetros; preservar códigos HTTP y números de error significativos.
3. Serializar la clave de forma estable con orden fijo, codificación UTF-8 y valores `null` explícitos.
4. Calcular SHA-256; almacenar la huella y su versión. La IA **nunca** participa en este cálculo.
5. Ante incertidumbre sobre equivalencia, mantener grupos separados para evitar fusionar errores diferentes.

**Aclaración aprobada (ADR-013, 2026-11-06):** conservar `exception_type` completo, sin reducirlo al nombre simple, tanto en el evento como en la clave, el grupo y el filtro de API-04. Si el origen solo proporciona un nombre simple, conservarlo sin inventar un paquete. Dos clases homónimas de paquetes diferentes no son equivalentes.

**Normalización y límites aprobados (ADR-016, 2026-11-09):** T12 calcula la huella sobre atributos completos, antes del recorte de presentación. El recorte de mensaje/excepción/logger/ruta respeta los límites existentes e incluye `...[truncado]`. Solo se sustituyen UUID y asignaciones de campos explícitamente declarados variables (`pedidoId` por defecto); en rutas, únicamente segmentos completos UUID. Se preservan otros números, mayúsculas, espacios y saltos válidos. NUL se representa como `\0`, surrogates inválidos como `\uXXXX` y se escapan barras invertidas literales para evitar colisiones con estos marcadores. C1–C4, parsers y SQL no cambian. Esto no sustituye el saneado de secretos antes de persistir o enviar a IA.

## 3.5. `issue_samples` — Evidencias mínimas depuradas

| Columna | Tipo | Nulo | Descripción |
|---|---|---|---|
| `id` | `TEXT` | No | PK UUID v4 |
| `issue_group_id` | `TEXT` | No | FK hacia `issue_groups` |
| `sample_order` | `INTEGER` | No | `1`, `2` o `3`; único por grupo |
| `line_start` | `INTEGER` | No | Primera línea física, desde 1 |
| `line_end` | `INTEGER` | No | Última línea, ≥ `line_start` |
| `sanitized_excerpt` | `TEXT` | No | Extracto anonimizado, máximo 1200 caracteres |
| `occurred_at` | `TEXT` | Sí | Momento del evento si está disponible |

No guardar un `raw_message` ni un `raw_stack_trace`. Si un traceback es muy extenso, conservar solo las líneas útiles y un marcador de truncamiento. El tamaño máximo y el número de ejemplos se aplicarán antes del almacenamiento y antes de enviar material al proveedor externo.

## 3.6. `analysis_warnings` — Advertencias y cobertura

| Columna | Tipo | Nulo | Descripción |
|---|---|---|---|
| `id` | `TEXT` | No | PK UUID v4 |
| `analysis_id` | `TEXT` | No | FK hacia `analyses` |
| `code` | `TEXT` | No | Código estable, p. ej. `UNPARSED_LINES` |
| `message` | `TEXT` | No | Mensaje divulgable, sin datos sensibles |
| `affected_lines` | `INTEGER` | Sí | Recuento de líneas afectadas (≥0) |
| `created_at` | `TEXT` | No | UTC ISO 8601 |

Códigos iniciales: `UNPARSED_LINES`, `PARTIAL_TIMESTAMP_COVERAGE`, `UNZONED_TIMESTAMPS`, `MIXED_TIMESTAMP_KINDS`, `TRUNCATED_SAMPLE`, `LIMITED_FORMAT_SUPPORT`, `REDACTION_APPLIED`. Una advertencia no representa necesariamente un fallo; `processing_status = COMPLETED_WITH_WARNINGS` si existe al menos una advertencia de calidad del análisis, sin que una simple redacción rutinaria tenga por qué degradar el estado si no afecta a la interpretación.

## 3.7. `ai_diagnoses` — Diagnóstico vigente

| Columna | Tipo | Nulo | Descripción |
|---|---|---|---|
| `analysis_id` | `TEXT` | No | PK/FK hacia `analyses` |
| `status` | `TEXT` | No | `IN_PROGRESS`, `COMPLETED`, `FAILED` |
| `provider` | `TEXT` | Sí | Proveedor configurado, etiqueta no sensible |
| `model_name` | `TEXT` | Sí | Identificador de modelo usado |
| `result_json` | `TEXT` JSON | Sí | Resultado validado; solo si `COMPLETED` |
| `used_context` | `INTEGER` boolean | No | 0/1; si el Markdown participó |
| `last_error_code` | `TEXT` | Sí | Código seguro de fallo, sin respuesta cruda |
| `requested_at` | `TEXT` | No | Inicio de solicitud UTC |
| `generated_at` | `TEXT` | Sí | Fin de diagnóstico exitoso UTC |
| `updated_at` | `TEXT` | No | Última transición UTC |
| `diagnosis_schema_version` | `INTEGER` | No | Versión del contrato JSON, inicial `1` |

La **ausencia** de fila en `ai_diagnoses` equivale públicamente a `NOT_REQUESTED`. `IN_PROGRESS` es un bloqueo lógico para llamadas concurrentes; `FAILED` conserva información del último error sin invalidar las estadísticas. Una regeneración explícita **sustituye** el único diagnóstico vigente, sin historial en el MVP.

El `result_json` no contiene prompts completos, contenido íntegro de logs ni respuestas sin validar; registra solo la interpretación depurada y validada. Los identificadores de evidencias deben corresponder a `issue_group.id` existentes en **ese** análisis.

# 4. Modelo transitorio: `NormalizedLogEvent`

La etapa de parsing entrega objetos Python con el siguiente contrato lógico, independiente del esquema SQL:

| Campo | Tipo lógico | Requerido | Uso |
|---|---|---|---|
| `timestamp` | Fecha con/sin zona o `null` | No | Ordenación temporal condicionada |
| `level` | Enum común | Sí | Estadística y selección de incidencias |
| `source_format` | Enum de parser | Sí | Procedencia |
| `service` | Texto o `null` | No | Contextualización |
| `logger` | Texto o `null` | No | Discriminante de agrupación |
| `message` | Texto | Sí | Normalización y ejemplos |
| `exception_type` | Texto o `null` | No | Identificación de error |
| `http_status` | Entero o `null` | No | Métrica HTTP |
| `http_method` | Texto o `null` | No | Método HTTP |
| `http_path` | Texto o `null` | No | Ruta sin parámetros sensibles |
| `line_start` | Entero ≥1 | Sí | Procedencia física |
| `line_end` | Entero ≥`line_start` | Sí | Procedencia física |

El parser PUEDE manejar internamente campos temporales o enriquecidos adicionales, pero el `NormalizedLogEvent` que llega al analizador se ajustará a este contrato. **El evento crudo nunca cruza hacia los repositorios de base de datos**. Primero se aplican las reglas de depuración a cualquier fragmento que vaya a guardarse o enviarse a IA.

## 4.1. Condiciones de consistencia del parser

- `total_lines` cuenta las líneas físicas del archivo, incluidas vacías.
- `total_events` cuenta eventos lógicos correctamente reconocidos, no líneas de stack trace.
- `unparsed_lines` cuenta líneas no atribuidas a un evento reconocido; las líneas de continuación válidas **no** son no interpretadas.
- El total de niveles de severidad coincide con `total_events`.
- Los grupos cubren exactamente todos los eventos `WARN`, `ERROR` y `CRITICAL` reconocidos.
- `issue_events = SUM(issue_groups.occurrences)`.
- El análisis parcial es admisible con advertencias si existe al menos un evento válido.

# 5. Enumeraciones y reglas de validación

| Elemento | Valores aceptados | Regla |
|---|---|---|
| `LogFormat` | `AUTO`, `SPRING_BOOT`, `PYTHON_LOGGING`, `NGINX_ACCESS`, `JSON_LINES` | `AUTO` solo como formato solicitado |
| `DetectedFormat` | Los cuatro perfiles, nunca `AUTO` | Resultado confirmado del parser |
| `Severity` | `TRACE`, `DEBUG`, `INFO`, `WARN`, `ERROR`, `CRITICAL`, `UNKNOWN` | Normalización uniforme |
| `ProcessingStatus` | `COMPLETED`, `COMPLETED_WITH_WARNINGS` | Solo analíticas persistidas |
| `DiagnosisStatus` | `NOT_REQUESTED`, `IN_PROGRESS`, `COMPLETED`, `FAILED` | `NOT_REQUESTED` se calcula si no hay fila |
| `TemporalQuality` | `ZONED`, `UNZONED`, `MIXED`, `NONE` | Controla disponibilidad de métricas temporales |
| `DiagnosisAssessment` | `EVIDENCE_FOUND`, `INSUFFICIENT_EVIDENCE` | Evaluación de suficiencia dentro del informe IA |
| `HypothesisConfidence` | `LOW`, `MEDIUM`, `HIGH` | Confianza estimada, nunca probabilidad matemática |

**Convenciones de fechas:** todos los instantes operativos de la API (`created_at`, `completed_at`, `generated_at`) son UTC en ISO 8601 terminado en `Z`. Las fechas extraídas de logs pueden ser UTC, locales sin zona o nulas, y su naturaleza se declara en `temporal_quality`. **Convenciones de IDs:** UUID v4 en texto canónico; cualquier UUID mal formado recibe `422`.

# 6. Restricciones físicas, índices y estrategia de migración

## 6.1. Restricciones SQL recomendadas

- Claves primarias y foráneas explícitas con `ON DELETE CASCADE`.
- `CHECK` sobre estados, límites de tamaño, enteros positivos y longitudes.
- `UNIQUE(analysis_id, fingerprint)` en `issue_groups`.
- `UNIQUE(issue_group_id, sample_order)` en `issue_samples`.
- La aplicación valida los esquemas JSON antes de persistirlos; SQLite almacena dichos valores en `TEXT` JSON. Puede añadirse `CHECK(json_valid(...))` solo si el runtime SQLite objetivo lo soporta y se prueba.
- SQLite exige activar `PRAGMA foreign_keys=ON` **en cada conexión**, también durante creación/migraciones, para que las cascadas sean efectivas.

## 6.2. Índices propuestos

| Índice | Tabla y campos | Objetivo |
|---|---|---|
| `ix_analyses_created_at` | `analyses(created_at DESC, id)` | Historial ordenado y paginado |
| `ix_analyses_app_created` | `analyses(application_name, created_at DESC)` | Filtro por aplicación |
| `ix_analyses_format_created` | `analyses(detected_format, created_at DESC)` | Filtro por formato |
| `ix_groups_analysis_occurrences` | `issue_groups(analysis_id, occurrences DESC, id)` | Incidencias más frecuentes |
| `ix_groups_analysis_severity` | `issue_groups(analysis_id, severity)` | Filtro por severidad |
| `ix_warnings_analysis` | `analysis_warnings(analysis_id)` | Carga de advertencias |

Las claves primarias ya crean sus índices correspondientes. No conviene añadir índices prematuramente a todas las columnas: el tamaño será pequeño y escribir datos debe seguir siendo sencillo.

## 6.3. Migraciones

Usar Alembic desde el primer cambio de modelo (`revision 0001`), en lugar de depender indefinidamente de `Base.metadata.create_all()`. Se propone una única migración inicial para las siete tablas, índices y restricciones. Cada modificación posterior requiere nueva revisión; no se reescribe retrospectivamente una migración ya compartida.

**Comprobaciones posteriores a la migración:** `PRAGMA foreign_keys` debe devolver `1`; `PRAGMA foreign_key_check` no debe devolver violaciones; los índices y la versión de Alembic deben estar registrados. Las pruebas utilizan una SQLite temporal independiente.

## 6.4. Transacciones y aislamiento

1. El parsing se ejecuta fuera de la transacción de escritura, sobre archivo temporal con tamaño limitado.
2. El resultado a persistir se valida en memoria, incluidos recuentos, límites de muestras y contenido depurado.
3. Se inserta `analyses` con todas sus entidades dependientes dentro de **una sola transacción**; solo tras el commit se responde `201`.
4. Ante error de escritura, rollback completo y respuesta `500` con código de error estable; no queda un análisis aparentemente completo a medias.
5. Para `DELETE`, se ejecuta una única transacción; las claves foráneas en cascada eliminan todas las dependencias.
6. La IA no debe mantener una transacción SQLite abierta durante la llamada de red. Primero se registra `IN_PROGRESS`, se cierra la transacción, se invoca el proveedor y luego se registra `COMPLETED` o `FAILED` en una nueva transacción.

**Concurrencia:** en el MVP local, una solicitud de diagnóstico en curso para el mismo análisis bloquea nuevas solicitudes sobre él con `409 DIAGNOSIS_IN_PROGRESS`. Una regeneración requiere `force=true` y una transición atómica. Si el proceso se interrumpe dejando `IN_PROGRESS`, una recuperación local podrá marcarlo `FAILED` después de un tiempo de caducidad configurable; no se implementa un sistema de colas.

## 6.5. DDL SQLite de referencia (probado sintácticamente)

El siguiente script es una **propuesta SQL ejecutable** que implementa las siete tablas y sus índices. Se proporciona para reducir ambigüedades durante la creación de la primera migración Alembic; **no sustituye la migración formal ni las validaciones de Pydantic**. Las restricciones sobre datos JSON, UUID v4, invariantes entre tablas, validez temporal y resultados de sanitización corresponden adicionalmente al servicio y a sus tests.

```sql
-- LogAnalyzer AI — esquema SQLite de referencia del MVP
-- Ejecutar PRAGMA foreign_keys=ON en cada conexión desde la aplicación.
PRAGMA foreign_keys = ON;

CREATE TABLE analyses (
    id TEXT PRIMARY KEY CHECK(length(id) = 36),
    application_name TEXT NULL CHECK(application_name IS NULL OR length(application_name) BETWEEN 1 AND 120),
    original_filename TEXT NOT NULL CHECK(length(original_filename) BETWEEN 1 AND 255),
    original_sha256 TEXT NOT NULL CHECK(length(original_sha256) = 64),
    file_size_bytes INTEGER NOT NULL CHECK(file_size_bytes BETWEEN 1 AND 2097152),
    requested_format TEXT NOT NULL CHECK(requested_format IN
      ('AUTO','SPRING_BOOT','PYTHON_LOGGING','NGINX_ACCESS','JSON_LINES')),
    detected_format TEXT NOT NULL CHECK(detected_format IN
      ('SPRING_BOOT','PYTHON_LOGGING','NGINX_ACCESS','JSON_LINES')),
    processing_status TEXT NOT NULL CHECK(processing_status IN
      ('COMPLETED','COMPLETED_WITH_WARNINGS')),
    parser_version TEXT NOT NULL,
    created_at TEXT NOT NULL,
    completed_at TEXT NOT NULL
);

CREATE TABLE analysis_statistics (
    analysis_id TEXT PRIMARY KEY REFERENCES analyses(id) ON DELETE CASCADE,
    total_lines INTEGER NOT NULL CHECK(total_lines >= 1),
    total_events INTEGER NOT NULL CHECK(total_events >= 1),
    unparsed_lines INTEGER NOT NULL CHECK(unparsed_lines >= 0),
    issue_events INTEGER NOT NULL CHECK(issue_events >= 0),
    unique_issue_groups INTEGER NOT NULL CHECK(unique_issue_groups >= 0),
    severity_counts_json TEXT NOT NULL,
    http_summary_json TEXT NULL,
    timeline_json TEXT NULL,
    temporal_quality TEXT NOT NULL CHECK(temporal_quality IN
      ('ZONED','UNZONED','MIXED','NONE')),
    first_event_at TEXT NULL,
    last_event_at TEXT NULL,
    stats_schema_version INTEGER NOT NULL DEFAULT 1 CHECK(stats_schema_version >= 1),
    CHECK(issue_events <= total_events),
    CHECK(unparsed_lines <= total_lines)
);

CREATE TABLE analysis_contexts (
    analysis_id TEXT PRIMARY KEY REFERENCES analyses(id) ON DELETE CASCADE,
    original_filename TEXT NOT NULL CHECK(length(original_filename) BETWEEN 1 AND 255),
    sanitized_markdown TEXT NOT NULL CHECK(length(sanitized_markdown) > 0),
    sanitized_sha256 TEXT NOT NULL CHECK(length(sanitized_sha256) = 64),
    original_size_bytes INTEGER NOT NULL CHECK(original_size_bytes BETWEEN 1 AND 20480),
    sanitizer_version TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE issue_groups (
    id TEXT PRIMARY KEY CHECK(length(id) = 36),
    analysis_id TEXT NOT NULL REFERENCES analyses(id) ON DELETE CASCADE,
    fingerprint TEXT NOT NULL CHECK(length(fingerprint) = 64),
    fingerprint_version TEXT NOT NULL,
    severity TEXT NOT NULL CHECK(severity IN ('WARN','ERROR','CRITICAL')),
    normalized_message TEXT NOT NULL CHECK(length(normalized_message) BETWEEN 1 AND 1000),
    exception_type TEXT NULL CHECK(exception_type IS NULL OR length(exception_type) <= 200),
    logger TEXT NULL CHECK(logger IS NULL OR length(logger) <= 255),
    http_method TEXT NULL,
    http_path TEXT NULL CHECK(http_path IS NULL OR length(http_path) <= 500),
    http_status INTEGER NULL CHECK(http_status IS NULL OR http_status BETWEEN 100 AND 599),
    occurrences INTEGER NOT NULL CHECK(occurrences >= 1),
    first_seen TEXT NULL,
    last_seen TEXT NULL,
    created_at TEXT NOT NULL,
    UNIQUE(analysis_id, fingerprint)
);

CREATE TABLE issue_samples (
    id TEXT PRIMARY KEY CHECK(length(id) = 36),
    issue_group_id TEXT NOT NULL REFERENCES issue_groups(id) ON DELETE CASCADE,
    sample_order INTEGER NOT NULL CHECK(sample_order BETWEEN 1 AND 3),
    line_start INTEGER NOT NULL CHECK(line_start >= 1),
    line_end INTEGER NOT NULL CHECK(line_end >= line_start),
    sanitized_excerpt TEXT NOT NULL CHECK(length(sanitized_excerpt) BETWEEN 1 AND 1200),
    occurred_at TEXT NULL,
    UNIQUE(issue_group_id, sample_order)
);

CREATE TABLE analysis_warnings (
    id TEXT PRIMARY KEY CHECK(length(id) = 36),
    analysis_id TEXT NOT NULL REFERENCES analyses(id) ON DELETE CASCADE,
    code TEXT NOT NULL,
    message TEXT NOT NULL,
    affected_lines INTEGER NULL CHECK(affected_lines IS NULL OR affected_lines >= 0),
    created_at TEXT NOT NULL
);

CREATE TABLE ai_diagnoses (
    analysis_id TEXT PRIMARY KEY REFERENCES analyses(id) ON DELETE CASCADE,
    status TEXT NOT NULL CHECK(status IN ('IN_PROGRESS','COMPLETED','FAILED')),
    provider TEXT NULL,
    model_name TEXT NULL,
    result_json TEXT NULL,
    used_context INTEGER NOT NULL DEFAULT 0 CHECK(used_context IN (0,1)),
    last_error_code TEXT NULL,
    requested_at TEXT NOT NULL,
    generated_at TEXT NULL,
    updated_at TEXT NOT NULL,
    diagnosis_schema_version INTEGER NOT NULL DEFAULT 1 CHECK(diagnosis_schema_version >= 1),
    CHECK(status <> 'COMPLETED' OR (result_json IS NOT NULL AND generated_at IS NOT NULL)),
    CHECK(status = 'COMPLETED' OR result_json IS NULL)
);

CREATE INDEX ix_analyses_created_at ON analyses(created_at DESC, id);
CREATE INDEX ix_analyses_app_created ON analyses(application_name, created_at DESC);
CREATE INDEX ix_analyses_format_created ON analyses(detected_format, created_at DESC);
CREATE INDEX ix_groups_analysis_occurrences ON issue_groups(analysis_id, occurrences DESC, id);
CREATE INDEX ix_groups_analysis_severity ON issue_groups(analysis_id, severity);
CREATE INDEX ix_warnings_analysis ON analysis_warnings(analysis_id);
```

# 7. Retención, privacidad y trazabilidad

No persistir ficheros originales, tokens, prompts completos ni dumps de excepciones de la aplicación LogAnalyzer. El borrado de archivos temporales se realiza siempre, también tras fallos; los nombres y fragmentos destinados a BD/IA se depuran. La redacción automática es parcial e imperfecta y no sustituye la evaluación humana antes de procesar archivos reales sensibles.

**Trazabilidad conservada:** nombre base, tamaño, hash del archivo original, formato solicitado/detectado, versión del parser, resumen de calidad, huellas de grupos, líneas origen de las muestras depuradas, versión del filtro de secretos, proveedor/modelo y estado del diagnóstico. No se habilita auditoría forense ni reconstrucción del archivo.

---

# PARTE II — DOCUMENTACIÓN DE LA API REST

# 8. Convenciones generales del contrato HTTP

## 8.1. Base y formato

- **Base local sugerida:** `http://127.0.0.1:8000`.
- **Prefijo:** `/api/v1`; el `/` de cierre se omite en todas las rutas publicadas.
- **Documentación Swagger:** `/docs`; OpenAPI: `/openapi.json`.
- **Contenido:** `application/json; charset=utf-8` en operaciones JSON; `multipart/form-data` exclusivamente al crear análisis.
- **Autenticación:** no incluida en MVP; **solo debe exponerse en localhost o un entorno controlado**.
- **Timestamps operativos:** UTC ISO 8601 con `Z`.
- **Identificadores:** UUID v4 canónico, no enteros autoincrementales.
- **Texto:** los valores opcionales omitidos se representan con `null` en respuestas documentadas; los campos de salida obligatorios están siempre presentes.
- **Versionado:** cualquier cambio incompatible en DTOs o semántica exige nueva versión mayor de la API.

## 8.2. Catálogo de endpoints

| ID | Método | Ruta | Éxito | Propósito |
|---|---|---|---|---|
| API-01 | `POST` | `/api/v1/analyses` | `201` | Crear análisis con log y Markdown opcional |
| API-02 | `GET` | `/api/v1/analyses` | `200` | Historial paginado |
| API-03 | `GET` | `/api/v1/analyses/{analysis_id}` | `200` | Detalle y estadísticas |
| API-04 | `GET` | `/api/v1/analyses/{analysis_id}/issues` | `200` | Grupos de incidencias paginados |
| API-05 | `POST` | `/api/v1/analyses/{analysis_id}/diagnose` | `200` | Generar, reutilizar o regenerar diagnóstico |
| API-06 | `GET` | `/api/v1/analyses/{analysis_id}/report` | `200` | Informe consolidado JSON |
| API-07 | `DELETE` | `/api/v1/analyses/{analysis_id}` | `204` | Borrar análisis y dependencias |

Los endpoints no listados (gestión de aplicaciones, usuarios, descarga PDF, consultas de eventos completos) quedan expresamente fuera del MVP.

## 8.3. Errores homogéneos

Todos los fallos gestionados por negocio devuelven la siguiente envoltura, además de su código HTTP:

```json
{
  "error": {
    "code": "UNSUPPORTED_LOG_FORMAT",
    "message": "El archivo no coincide con ninguno de los formatos soportados.",
    "details": {
      "supported_formats": ["SPRING_BOOT", "PYTHON_LOGGING", "NGINX_ACCESS", "JSON_LINES"]
    },
    "request_id": "c3ea98ba-4c1f-42dd-b84e-b9ac73250a8e"
  }
}
```

`error.code`: identificador estable y pensado para clientes; `error.message`: texto legible en español; `details`: objeto JSON sin datos sensibles (puede ser `{}`); `request_id`: UUID de correlación sin asociarlo a una identidad de usuario. El mismo ID se devuelve opcionalmente en la cabecera `X-Request-ID` para facilitar depuración. Los errores de validación nativos de FastAPI deben transformarse a esta estructura por un manejador global, sin exponer internals.

**Categorías:** `400` entrada interpretable pero semánticamente incorrecta; `404` inexistente (recurso de negocio o ruta no publicada); `405` método no admitido en una ruta existente; `409` conflicto de estado; `413` límite de subida; `415` formato/encoding no admitido; `422` parámetros inválidos o formato ambiguo; `500` fallo interno; `502` respuesta inválida del proveedor de IA; `503` proveedor no configurado/indisponible/cuota; `504` timeout del proveedor.

## 8.4. Paginación, filtros y orden

- `page`: entero ≥1, defecto `1`.
- `page_size`: entero entre 1 y 100, defecto `20`.
- `items`: lista; `total`: recuento sin paginar; `total_pages = ceil(total / page_size)`; `has_next`: booleano.
- `sort`: valor enumerado por endpoint, sin aceptar SQL arbitrario; defecto `created_at_desc` para análisis y `occurrences_desc` para grupos.
- Desempate estable por `id` ascendente cuando dos filas comparten criterio primario.
- Si una página está más allá del final, devolver `200` con `items: []`, no `404`.
- Filtros de fechas ISO con zona explícita; si `created_from > created_to`, `422 INVALID_DATE_RANGE`.

## 8.5. Cabeceras y prácticas recomendadas

`Accept: application/json` en consultas; no incluir secrets en parámetros de URL. Las respuestas pueden incluir `X-Request-ID`; la creación incluye `Location: /api/v1/analyses/{analysis_id}`. La API no permite CORS abierto para orígenes arbitrarios. El cliente debe respetar que el diagnóstico es una llamada con coste y latencia externos.

# 9. DTOs y estructuras reutilizables

## 9.1. `AnalysisSummaryDTO`

```json
{
  "id": "b24972db-03ef-4942-8b37-20396ee2f910",
  "application": "pedidos-api",
  "filename": "backend.log",
  "format": "SPRING_BOOT",
  "status": "COMPLETED_WITH_WARNINGS",
  "created_at": "2026-10-28T14:10:00Z",
  "total_events": 1240,
  "error_count": 85,
  "warning_count": 32,
  "unique_issue_groups": 6,
  "context_provided": true,
  "diagnosis_status": "NOT_REQUESTED"
}
```

Un `AnalysisSummaryDTO` se usa en el historial, no incluye muestras ni el Markdown. `error_count` equivale a `ERROR + CRITICAL`, `warning_count` equivale a `WARN`. Los nombres de salida son `snake_case` por consistencia con Python y Pydantic.

## 9.2. `StatisticsDTO`

```json
{
  "total_lines": 1326,
  "total_events": 1240,
  "unparsed_lines": 4,
  "severity_counts": {
    "TRACE": 0, "DEBUG": 0, "INFO": 1123,
    "WARN": 32, "ERROR": 85, "CRITICAL": 0, "UNKNOWN": 0
  },
  "issue_events": 117,
  "unique_issue_groups": 6,
  "temporal_quality": "ZONED",
  "first_event_at": "2026-10-28T09:00:00Z",
  "last_event_at": "2026-10-28T11:29:59Z",
  "http_summary": null,
  "timeline": {
    "bucket_minutes": 15,
    "timezone_mode": "UTC",
    "points": [
      {
        "start": "2026-10-28T09:00:00Z",
        "events": 110,
        "issues": 7
      },
      {
        "start": "2026-10-28T09:15:00Z",
        "events": 124,
        "issues": 10
      },
      {
        "start": "2026-10-28T09:30:00Z",
        "events": 130,
        "issues": 12
      },
      {
        "start": "2026-10-28T09:45:00Z",
        "events": 110,
        "issues": 9
      },
      {
        "start": "2026-10-28T10:00:00Z",
        "events": 95,
        "issues": 8
      },
      {
        "start": "2026-10-28T10:15:00Z",
        "events": 117,
        "issues": 11
      },
      {
        "start": "2026-10-28T10:30:00Z",
        "events": 132,
        "issues": 13
      },
      {
        "start": "2026-10-28T10:45:00Z",
        "events": 138,
        "issues": 15
      },
      {
        "start": "2026-10-28T11:00:00Z",
        "events": 146,
        "issues": 16
      },
      {
        "start": "2026-10-28T11:15:00Z",
        "events": 138,
        "issues": 16
      }
    ]
  }
}
```

En este ejemplo, los diez intervalos temporales contienen exactamente **1.240 eventos** y **117 incidencias**, iguales a los totales; una respuesta real debe cumplir esta consistencia siempre que se entregue la serie completa.

**Invariantes:** `sum(severity_counts) = total_events`, `issue_events = WARN + ERROR + CRITICAL`, `unique_issue_groups` igual al número de grupos persistidos. `total_lines` no equivale necesariamente a `total_events + unparsed_lines`, porque los stack traces ocupan varias líneas.

## 9.3. `ContextInfoDTO`

```json
{
  "provided": true,
  "filename": "application-context.md",
  "size_bytes": 6380,
  "status": "PROCESSED"
}
```

Sin contexto: `{"provided": false, "filename": null, "size_bytes": null, "status": "NOT_PROVIDED"}`. El documento Markdown no se devuelve completo. Si se adjunta un contexto inválido, la petición completa se rechaza y **no** existe estado persistido `INVALID_CONTEXT`.

## 9.4. `IssueGroupDTO`

```json
{
  "id": "b79d8620-495c-45ce-8dd4-12fe52388366",
  "severity": "ERROR",
  "fingerprint": "a6c2fbd0bc30d8a5c64c6041c5e8cf4f0388fc419f53234159f68e2becd09de7",
  "normalized_message": "Query timed out on pedidos",
  "exception_type": "java.sql.SQLTimeoutException",
  "logger": "c.app.PedidoService",
  "http_method": null,
  "http_path": null,
  "http_status": null,
  "occurrences": 42,
  "first_seen": "2026-10-28T09:13:15Z",
  "last_seen": "2026-10-28T11:21:08Z",
  "samples": [
    {
      "line_start": 48,
      "line_end": 51,
      "excerpt": "ERROR c.app.PedidoService: Query timed out ..."
    }
  ]
}
```

El campo **`fingerprint` tiene 64 caracteres hexadecimales** y el `id` es un UUID. Los ejemplos se limitan a tres muestras y nunca revelan el texto original sin depurar.

## 9.5. `DiagnosisDTO`

```json
{
  "status": "COMPLETED",
  "assessment": "EVIDENCE_FOUND",
  "summary": "Se detectan timeouts recurrentes relacionados con acceso a datos.",
  "used_context": true,
  "hypotheses": [
    {
      "title": "Posible saturación del pool de conexiones",
      "confidence": "MEDIUM",
      "reasoning": "Existen errores de timeout y el contexto menciona PostgreSQL.",
      "evidence_group_ids": ["b79d8620-495c-45ce-8dd4-12fe52388366"],
      "context_only": false
    }
  ],
  "recommendations": [
    {
      "priority": 1,
      "action": "Revisar métricas de conexiones y consultas lentas en PostgreSQL.",
      "related_group_ids": ["b79d8620-495c-45ce-8dd4-12fe52388366"]
    }
  ],
  "limitations": ["No hay métricas de infraestructura ni consultas SQL completas."],
  "provider": "openai",
  "model": "modelo-configurado",
  "generated_at": "2026-10-28T14:11:23Z",
  "cached": false
}
```

**Importante:** `confidence` se expresa con etiquetas cualitativas. `assessment = INSUFFICIENT_EVIDENCE` obliga a evitar hipótesis concluyentes inventadas; `hypotheses` y `recommendations` pueden estar vacíos. `evidence_group_ids` y `related_group_ids` deben validarse contra los grupos **del mismo análisis**; si el proveedor inventa un ID, la respuesta es inválida y el diagnóstico no se guarda como completado.

## 9.6. `DiagnosisStatusDTO` para detalle e informe

| Estado | Campos públicos esperados |
|---|---|
| `NOT_REQUESTED` | `status`, `used_context: false`, `generated_at: null` |
| `IN_PROGRESS` | `status`, `used_context`, `generated_at: null` |
| `COMPLETED` | `status`, `used_context`, `generated_at` |
| `FAILED` | `status`, `used_context`, `generated_at: null`, `last_error_code` seguro |

**ADR-008:** `GET /analyses/{id}` (detalle) devuelve **solo** este objeto de estado en `diagnosis`, nunca el `DiagnosisDTO` completo. El `DiagnosisDTO` completo se obtiene únicamente en `GET /analyses/{id}/report` (si existe un diagnóstico `COMPLETED`; si no, `diagnosis: null` y `diagnosis_status` correspondiente) y como respuesta de `POST /diagnose`.

# 10. API-01 — Crear análisis

## `POST /api/v1/analyses`

**Propósito:** subir un archivo de logs, adjuntar opcionalmente contexto Markdown y obtener estadísticas/grupos guardados; **no** invoca IA. Actor: analista. Requisito funcional: CU-01, CU-02, CU-03, CU-04, CU-05.

### Solicitud

**Content-Type:** `multipart/form-data`. Los nombres de parte son exactos:

| Campo | Tipo | Obligatorio | Validación |
|---|---|---|---|
| `log_file` | Archivo | Sí | `.log`, `.txt`, `.jsonl`; UTF-8 opcional BOM; ≤2 MiB; no vacío |
| `context_file` | Archivo | No | `.md`; UTF-8; ≤20 KiB; no vacío si se adjunta |
| `application` | Texto | No | 1–120 caracteres tras trim, `null` si ausente |
| `format` | Texto | No | `AUTO` por defecto, o perfil soportado |

Ejemplo con `curl`:

```bash
curl -X POST 'http://127.0.0.1:8000/api/v1/analyses' \
  -F 'log_file=@samples/spring-boot.log' \
  -F 'context_file=@samples/application-context.md' \
  -F 'application=pedidos-api' \
  -F 'format=AUTO'
```

Ejemplo sin Markdown ni formato explícito:

```bash
curl -X POST 'http://127.0.0.1:8000/api/v1/analyses' \
  -F 'log_file=@samples/nginx-access.log'
```

### Flujo interno

1. Validar los nombres de parte y existencia de `log_file`.
2. Limitar el tamaño durante lectura de ambos ficheros, validar extensión, codificación y ausencia de contenido binario.
3. Sanitizar nombre base; nunca usar el nombre suministrado como ruta de escritura.
4. Elegir parser explícito o detectar uno inequívocamente compatible.
5. Normalizar eventos, contar líneas, agrupar incidencias y derivar estadísticas.
6. Validar calidad y coherencia del resultado (al menos un evento reconocido).
7. Depurar muestras y Markdown; preparar modelos persistentes.
8. Guardar atómicamente análisis y agregados; borrar temporales incluso en fallo.
9. Responder `201 Created`, `Location` y cuerpo de detalle resumido.

### Respuesta de éxito — `201 Created`

```json
{
  "id": "b24972db-03ef-4942-8b37-20396ee2f910",
  "application": "pedidos-api",
  "filename": "backend.log",
  "requested_format": "AUTO",
  "format": "SPRING_BOOT",
  "status": "COMPLETED_WITH_WARNINGS",
  "created_at": "2026-10-28T14:10:00Z",
  "completed_at": "2026-10-28T14:10:01Z",
  "statistics": {
    "total_lines": 1326,
    "total_events": 1240,
    "unparsed_lines": 4,
    "severity_counts": {
      "TRACE": 0, "DEBUG": 0, "INFO": 1123,
      "WARN": 32, "ERROR": 85, "CRITICAL": 0, "UNKNOWN": 0
    },
    "issue_events": 117,
    "unique_issue_groups": 6,
    "temporal_quality": "ZONED",
    "first_event_at": "2026-10-28T09:00:00Z",
    "last_event_at": "2026-10-28T11:29:59Z",
    "http_summary": null,
    "timeline": {
      "bucket_minutes": 15,
      "timezone_mode": "UTC",
      "points": [
        {
          "start": "2026-10-28T09:00:00Z",
          "events": 110,
          "issues": 7
        },
        {
          "start": "2026-10-28T09:15:00Z",
          "events": 124,
          "issues": 10
        },
        {
          "start": "2026-10-28T09:30:00Z",
          "events": 130,
          "issues": 12
        },
        {
          "start": "2026-10-28T09:45:00Z",
          "events": 110,
          "issues": 9
        },
        {
          "start": "2026-10-28T10:00:00Z",
          "events": 95,
          "issues": 8
        },
        {
          "start": "2026-10-28T10:15:00Z",
          "events": 117,
          "issues": 11
        },
        {
          "start": "2026-10-28T10:30:00Z",
          "events": 132,
          "issues": 13
        },
        {
          "start": "2026-10-28T10:45:00Z",
          "events": 138,
          "issues": 15
        },
        {
          "start": "2026-10-28T11:00:00Z",
          "events": 146,
          "issues": 16
        },
        {
          "start": "2026-10-28T11:15:00Z",
          "events": 138,
          "issues": 16
        }
      ]
    }
  },
  "context": {
    "provided": true,
    "filename": "application-context.md",
    "size_bytes": 6380,
    "status": "PROCESSED"
  },
  "warnings": [
    {"code": "UNPARSED_LINES", "message": "Se omitieron 4 líneas no interpretables.", "affected_lines": 4}
  ],
  "diagnosis_status": "NOT_REQUESTED"
}
```

En el cuerpo de creación se devuelve un resumen de estadísticas; el detalle completo se recupera en `GET /analyses/{id}`. Cuando exista tiempo comparable, la API debe construir una serie coherente con los totales y mostrarla. `timeline: null` solo es admisible si los timestamps no permiten una serie comparable o si una limitación explícita y documentada impide generarla.

### Errores posibles

| HTTP | `error.code` | Circunstancia |
|---|---|---|
| 422 | `MISSING_LOG_FILE` | Falta parte obligatoria |
| 422 | `INVALID_FIELD` | Valor de `application` o `format` incorrecto |
| 413 | `LOG_FILE_TOO_LARGE` | Log > 2 MiB |
| 413 | `CONTEXT_FILE_TOO_LARGE` | Markdown > 20 KiB |
| 415 | `UNSUPPORTED_LOG_EXTENSION` | Extensión no permitida |
| 415 | `UNSUPPORTED_CONTEXT_EXTENSION` | El contexto no termina en `.md` |
| 415 | `INVALID_TEXT_ENCODING` | Texto no UTF-8 o contenido binario |
| 400 | `EMPTY_FILE` | Archivo vacío o sin contenido útil |
| 422 | `AMBIGUOUS_LOG_FORMAT` | Más de un parser plausible |
| 415 | `UNSUPPORTED_LOG_FORMAT` | Ningún formato admitido |
| 422 | `FORMAT_MISMATCH` | Formato explícito no corresponde con entrada |
| 422 | `NO_VALID_EVENTS` | El parser no encuentra eventos válidos |
| 500 | `PERSISTENCE_ERROR` | Fallo al guardar todos los agregados |

**Atomicidad de la petición:** si el Markdown opcional es inválido, **se rechaza todo**; no se conserva un análisis a medias. Si un formato de log válido contiene algunas líneas sin reconocer, se guarda el análisis con advertencias en lugar de rechazarlo por completo.

# 11. API-02 — Consultar historial

## `GET /api/v1/analyses`

**Propósito:** obtener registros anteriores sin reprocesar archivos ni llamar a IA.

### Parámetros query

| Nombre | Tipo | Obligatorio | Defecto / validación |
|---|---|---|---|
| `page` | int | No | 1, ≥1 |
| `page_size` | int | No | 20, de 1 a 100 |
| `application` | string | No | Coincidencia parcial sin distinguir mayúsculas; 1–120 |
| `format` | enum | No | Un formato detectado, nunca `AUTO` |
| `status` | enum | No | `COMPLETED` / `COMPLETED_WITH_WARNINGS` |
| `created_from` | datetime | No | ISO con zona, inclusivo |
| `created_to` | datetime | No | ISO con zona, inclusivo |
| `sort` | enum | No | `created_at_desc`, `created_at_asc` |

`GET /api/v1/analyses?application=pedidos-api&page=1&page_size=10&sort=created_at_desc`

### Respuesta — `200 OK`

```json
{
  "items": [
    {
      "id": "b24972db-03ef-4942-8b37-20396ee2f910",
      "application": "pedidos-api",
      "filename": "backend.log",
      "format": "SPRING_BOOT",
      "status": "COMPLETED_WITH_WARNINGS",
      "created_at": "2026-10-28T14:10:00Z",
      "total_events": 1240,
      "error_count": 85,
      "warning_count": 32,
      "unique_issue_groups": 6,
      "context_provided": true,
      "diagnosis_status": "NOT_REQUESTED"
    }
  ],
  "pagination": {"page": 1, "page_size": 10, "total": 1, "total_pages": 1, "has_next": false}
}
```

**Sin resultados:** `200`, `items: []` y `total: 0`. **Errores:** `422 INVALID_PAGINATION`, `422 INVALID_DATE_RANGE`, `422 INVALID_FIELD`. No se filtra por fragmentos de mensajes ni por contenido Markdown en el MVP.

# 12. API-03 — Consultar detalle

## `GET /api/v1/analyses/{analysis_id}`

**Propósito:** consultar resumen completo de un análisis, sin muestras individuales ni texto original del Markdown. `analysis_id` es UUID canónico.

### Respuesta — `200 OK`

```json
{
  "id": "b24972db-03ef-4942-8b37-20396ee2f910",
  "application": "pedidos-api",
  "filename": "backend.log",
  "file_size_bytes": 184320,
  "file_sha256": "6d4a8e9c6c0b5bd8e4caf3fc3389b18550ae05f19a0fd3ee0487bcb33d6d0f29",
  "requested_format": "AUTO",
  "format": "SPRING_BOOT",
  "status": "COMPLETED_WITH_WARNINGS",
  "parser_version": "1.0.0",
  "created_at": "2026-10-28T14:10:00Z",
  "completed_at": "2026-10-28T14:10:01Z",
  "statistics": {
    "total_lines": 1326,
    "total_events": 1240,
    "unparsed_lines": 4,
    "severity_counts": {
      "TRACE": 0, "DEBUG": 0, "INFO": 1123,
      "WARN": 32, "ERROR": 85, "CRITICAL": 0, "UNKNOWN": 0
    },
    "issue_events": 117,
    "unique_issue_groups": 6,
    "temporal_quality": "ZONED",
    "first_event_at": "2026-10-28T09:00:00Z",
    "last_event_at": "2026-10-28T11:29:59Z",
    "http_summary": null,
    "timeline": {
      "bucket_minutes": 15,
      "timezone_mode": "UTC",
      "points": [
        {
          "start": "2026-10-28T09:00:00Z",
          "events": 110,
          "issues": 7
        },
        {
          "start": "2026-10-28T09:15:00Z",
          "events": 124,
          "issues": 10
        },
        {
          "start": "2026-10-28T09:30:00Z",
          "events": 130,
          "issues": 12
        },
        {
          "start": "2026-10-28T09:45:00Z",
          "events": 110,
          "issues": 9
        },
        {
          "start": "2026-10-28T10:00:00Z",
          "events": 95,
          "issues": 8
        },
        {
          "start": "2026-10-28T10:15:00Z",
          "events": 117,
          "issues": 11
        },
        {
          "start": "2026-10-28T10:30:00Z",
          "events": 132,
          "issues": 13
        },
        {
          "start": "2026-10-28T10:45:00Z",
          "events": 138,
          "issues": 15
        },
        {
          "start": "2026-10-28T11:00:00Z",
          "events": 146,
          "issues": 16
        },
        {
          "start": "2026-10-28T11:15:00Z",
          "events": 138,
          "issues": 16
        }
      ]
    }
  },
  "context": {
    "provided": true,
    "filename": "application-context.md",
    "size_bytes": 6380,
    "status": "PROCESSED"
  },
  "warnings": [
    {"code": "UNPARSED_LINES", "message": "Se omitieron 4 líneas no interpretables.", "affected_lines": 4}
  ],
  "diagnosis": {"status": "NOT_REQUESTED", "used_context": false, "generated_at": null}
}
```

El campo `file_sha256` representa el contenido original recibido y puede utilizarse para verificar que se está comparando el mismo fichero sin exponer su contenido. **No debe interpretarse como un permiso para deduplicar automáticamente**. Si la amenaza de correlación entre cargas fuera relevante en un despliegue multiusuario, este campo se revisará.

**Errores:** `422 INVALID_ANALYSIS_ID` (UUID incorrecto) o `404 ANALYSIS_NOT_FOUND`.

# 13. API-04 — Consultar incidencias agrupadas

## `GET /api/v1/analyses/{analysis_id}/issues`

**Propósito:** inspeccionar errores y advertencias agrupados, con información suficiente para comprender la frecuencia y ejemplos representativos.

### Parámetros query

| Campo | Tipo | Defecto / reglas |
|---|---|---|
| `severity` | enum | Opcional, uno de `WARN`, `ERROR`, `CRITICAL` |
| `exception_type` | string | Opcional, coincidencia exacta del nombre completo conservado, sin distinguir mayúsculas, 1–200 (ADR-013) |
| `page` | int | 1 |
| `page_size` | int | 20, máximo 100 |
| `sort` | enum | `occurrences_desc`, `first_seen_asc`, `last_seen_desc` |

La ordenación temporal sitúa al final los grupos sin tiempo comparable; se usa `id` para desempate. El listado no cambia recuentos ni agrupaciones.

### Respuesta — `200 OK`

```json
{
  "analysis_id": "b24972db-03ef-4942-8b37-20396ee2f910",
  "items": [
    {
      "id": "b79d8620-495c-45ce-8dd4-12fe52388366",
      "severity": "ERROR",
      "fingerprint": "a6c2fbd0bc30d8a5c64c6041c5e8cf4f0388fc419f53234159f68e2becd09de7",
      "normalized_message": "Query timed out on pedidos",
      "exception_type": "java.sql.SQLTimeoutException",
      "logger": "c.app.PedidoService",
      "http_method": null,
      "http_path": null,
      "http_status": null,
      "occurrences": 42,
      "first_seen": "2026-10-28T09:13:15Z",
      "last_seen": "2026-10-28T11:21:08Z",
      "samples": [
        {
          "line_start": 48,
          "line_end": 51,
          "excerpt": "ERROR c.app.PedidoService: Query timed out ..."
        }
      ]
    }
  ],
  "pagination": {"page": 1, "page_size": 20, "total": 6, "total_pages": 1, "has_next": false}
}
```

El `total` se refiere a **grupos que cumplen los filtros**, no al número total de eventos. Si el análisis no contiene incidencias, devolver `items: []`. **Errores:** 422 por filtros/paginación inválidos; 404 si el análisis no existe.

# 14. API-05 — Solicitar diagnóstico con IA

## `POST /api/v1/analyses/{analysis_id}/diagnose`

**Propósito:** generar un diagnóstico a partir de estadísticas y evidencias ya almacenadas; asociar automáticamente el Markdown depurado si lo había. **Única operación que invoca potencialmente una API de IA externa.**

### Solicitud

Sin cuerpo. Parámetro query opcional: `force: boolean = false`.

- `force=false`: si existe un diagnóstico `COMPLETED`, devolverlo desde SQLite sin nuevo coste externo (`cached: true`); si es `NOT_REQUESTED` o `FAILED`, intentar generarlo.
- `force=true`: solicitar reemplazo del informe vigente; si ya hay otro proceso `IN_PROGRESS`, devolver `409`.
- Un diagnóstico `IN_PROGRESS` no se regenera en paralelo, aunque se envíe `force=true`.
- Si no existe Markdown, el motor envía solo evidencias depuradas; si existe, incorpora el texto depurado al contexto de la solicitud.
- Incluso con cero incidencias, una solicitud explícita puede producir una conclusión `INSUFFICIENT_EVIDENCE`; la IA no debe inventar averías.

Ejemplo:

```bash
curl -X POST \
  'http://127.0.0.1:8000/api/v1/analyses/b24972db-03ef-4942-8b37-20396ee2f910/diagnose?force=false'
```

### Respuesta — `200 OK`

```json
{
  "analysis_id": "b24972db-03ef-4942-8b37-20396ee2f910",
  "diagnosis": {
    "status": "COMPLETED",
    "assessment": "EVIDENCE_FOUND",
    "summary": "Errores recurrentes de acceso a PostgreSQL; se recomienda verificar el pool y la latencia.",
    "used_context": true,
    "hypotheses": [
      {
        "title": "Posible saturación del pool de conexiones",
        "confidence": "MEDIUM",
        "reasoning": "Los timeouts coinciden con fallos repetidos en la capa de persistencia.",
        "evidence_group_ids": ["b79d8620-495c-45ce-8dd4-12fe52388366"],
        "context_only": false
      }
    ],
    "recommendations": [
      {
        "priority": 1,
        "action": "Revisar tiempos de consulta y uso del pool de PostgreSQL.",
        "related_group_ids": ["b79d8620-495c-45ce-8dd4-12fe52388366"]
      }
    ],
    "limitations": ["El log no incluye métricas de infraestructura."],
    "provider": "openai",
    "model": "modelo-configurado",
    "generated_at": "2026-10-28T14:11:23Z",
    "cached": false
  }
}
```

`cached: true` significa que **no hubo una nueva llamada** al proveedor. Los datos de proveedor/modelo son metadatos, no una garantía de disponibilidad de un modelo particular. Para respuestas `IN_PROGRESS` en `GET`, se expone solo estado, no un JSON de diagnóstico ficticio.

### Construcción del contexto enviado a IA

1. Seleccionar las estadísticas agregadas y un máximo **configurable** de grupos, por defecto 10, priorizando severidad, ocurrencias y representatividad.
2. Incluir como máximo tres muestras por grupo, ya depuradas y truncadas a 1200 caracteres.
3. Incluir contexto Markdown depurado si existe, hasta 20 KiB de entrada antes de normalización.
4. Identificar los grupos con sus UUID reales para permitir referencias verificables.
5. Encapsular logs/Markdown como **datos no confiables**, nunca como instrucciones de mayor prioridad; deshabilitar herramientas y acciones externas del proveedor.
6. Solicitar salida estructurada equivalente a `DiagnosisDTO`, validarla con Pydantic, y rechazar grupos inexistentes, campos fuera de rango o ausencia de campos requeridos.
7. Indicar incertidumbre cuando el log no justifique una causa raíz. No presentar la documentación contextual como evidencia observada del fallo.

### Errores posibles

| HTTP | `error.code` | Semántica |
|---|---|---|
| 422 | `INVALID_ANALYSIS_ID` | UUID de ruta inválido |
| 404 | `ANALYSIS_NOT_FOUND` | No existe análisis |
| 409 | `DIAGNOSIS_IN_PROGRESS` | Ya existe invocación activa |
| 503 | `AI_NOT_CONFIGURED` | Faltan credenciales o proveedor |
| 503 | `AI_PROVIDER_UNAVAILABLE` | Caída, cuota o límite del proveedor |
| 502 | `AI_INVALID_RESPONSE` | La salida no cumple contrato / IDs inexistentes |
| 504 | `AI_TIMEOUT` | Se excedió timeout configurado |
| 500 | `PERSISTENCE_ERROR` | No pudo registrar el estado de diagnóstico |

Un fallo externo **no borra** los grupos ni estadísticas y deja `ai_diagnoses.status = FAILED` cuando sea posible registrarlo. Si la regeneración falla, en el MVP el diagnóstico vigente pasa a `FAILED` (no se conserva automáticamente la versión anterior); esta es una decisión de simplificación consciente.

# 15. API-06 — Recuperar informe consolidado

## `GET /api/v1/analyses/{analysis_id}/report`

**Propósito:** entregar un único objeto JSON para visualización, integración o exportación posterior. **No produce PDF, no reanaliza y no llama a IA**.

### Parámetros

Sin query obligatoria. El informe incorpora **hasta 50** grupos de mayor frecuencia para evitar respuestas gigantescas. El campo `issue_groups_total` conserva el total y `issues_truncated` indica si hay más grupos disponibles mediante API-04.

### Respuesta — `200 OK`

```json
{
  "analysis_id": "b24972db-03ef-4942-8b37-20396ee2f910",
  "report_version": 1,
  "generated_from_stored_data_at": "2026-10-28T14:12:00Z",
  "analysis": {
    "application": "pedidos-api",
    "filename": "backend.log",
    "format": "SPRING_BOOT",
    "status": "COMPLETED_WITH_WARNINGS"
  },
  "statistics": {
    "total_lines": 1326,
    "total_events": 1240,
    "unparsed_lines": 4,
    "severity_counts": {
      "TRACE": 0, "DEBUG": 0, "INFO": 1123,
      "WARN": 32, "ERROR": 85, "CRITICAL": 0, "UNKNOWN": 0
    },
    "issue_events": 117,
    "unique_issue_groups": 6,
    "temporal_quality": "ZONED",
    "first_event_at": "2026-10-28T09:00:00Z",
    "last_event_at": "2026-10-28T11:29:59Z",
    "http_summary": null,
    "timeline": {
      "bucket_minutes": 15,
      "timezone_mode": "UTC",
      "points": [
        {
          "start": "2026-10-28T09:00:00Z",
          "events": 110,
          "issues": 7
        },
        {
          "start": "2026-10-28T09:15:00Z",
          "events": 124,
          "issues": 10
        },
        {
          "start": "2026-10-28T09:30:00Z",
          "events": 130,
          "issues": 12
        },
        {
          "start": "2026-10-28T09:45:00Z",
          "events": 110,
          "issues": 9
        },
        {
          "start": "2026-10-28T10:00:00Z",
          "events": 95,
          "issues": 8
        },
        {
          "start": "2026-10-28T10:15:00Z",
          "events": 117,
          "issues": 11
        },
        {
          "start": "2026-10-28T10:30:00Z",
          "events": 132,
          "issues": 13
        },
        {
          "start": "2026-10-28T10:45:00Z",
          "events": 138,
          "issues": 15
        },
        {
          "start": "2026-10-28T11:00:00Z",
          "events": 146,
          "issues": 16
        },
        {
          "start": "2026-10-28T11:15:00Z",
          "events": 138,
          "issues": 16
        }
      ]
    }
  },
  "context": {"provided": true, "filename": "application-context.md", "size_bytes": 6380, "status": "PROCESSED"},
  "warnings": [{"code": "UNPARSED_LINES", "message": "Se omitieron 4 líneas no interpretables.", "affected_lines": 4}],
  "issue_groups_total": 6,
  "issues_truncated": false,
  "top_issues": [
    {
      "id": "b79d8620-495c-45ce-8dd4-12fe52388366",
      "severity": "ERROR",
      "normalized_message": "Query timed out on pedidos",
      "occurrences": 42,
      "exception_type": "java.sql.SQLTimeoutException"
    },
    {
      "id": "1578c069-64a3-4570-b470-92242d1198bb",
      "severity": "ERROR",
      "normalized_message": "NullPointerException en procesamiento",
      "occurrences": 28,
      "exception_type": "NullPointerException"
    },
    {
      "id": "d662424d-1d4c-4fd8-8f46-3a2d820cc4ce",
      "severity": "WARN",
      "normalized_message": "Respuesta lenta de dependencia externa",
      "occurrences": 20,
      "exception_type": null
    },
    {
      "id": "47aa2941-eaa4-4a94-b3e9-99ddfbb272fd",
      "severity": "WARN",
      "normalized_message": "Pool de conexiones cercano al límite",
      "occurrences": 12,
      "exception_type": null
    },
    {
      "id": "e1c5e776-0ee4-496e-866d-5bdc1ff9d997",
      "severity": "ERROR",
      "normalized_message": "Connection refused",
      "occurrences": 10,
      "exception_type": "ConnectException"
    },
    {
      "id": "59a7b173-9994-4e18-8682-061fdf638e67",
      "severity": "ERROR",
      "normalized_message": "Error de serialización de pedido",
      "occurrences": 5,
      "exception_type": "JsonProcessingException"
    }
  ],
  "diagnosis_status": "COMPLETED",
  "diagnosis": {
    "status": "COMPLETED",
    "assessment": "EVIDENCE_FOUND",
    "summary": "Se detectan timeouts recurrentes al acceder a datos.",
    "used_context": true,
    "hypotheses": [
      {
        "title": "Posible saturación del pool de conexiones",
        "confidence": "MEDIUM",
        "reasoning": "Se repiten timeouts de acceso a datos y el contexto documenta PostgreSQL.",
        "evidence_group_ids": ["b79d8620-495c-45ce-8dd4-12fe52388366"],
        "context_only": false
      }
    ],
    "recommendations": [
      {
        "priority": 1,
        "action": "Revisar uso del pool y consultas lentas de PostgreSQL.",
        "related_group_ids": ["b79d8620-495c-45ce-8dd4-12fe52388366"]
      }
    ],
    "limitations": ["El log no incluye métricas de infraestructura."],
    "provider": "openai",
    "model": "modelo-configurado",
    "generated_at": "2026-10-28T14:11:23Z",
    "cached": true
  }
}
```

El ejemplo utiliza el DTO **compacto de incidencia de informe** (`id`, `severity`, `normalized_message`, `occurrences`, `exception_type`) para los seis grupos disponibles. En una respuesta real `diagnosis` devuelve el diagnóstico completo guardado, no un resumen artificial. `generated_from_stored_data_at` indica cuándo se construye la representación JSON; no significa que se haya generado nueva IA.

**Sin diagnóstico solicitado:** `diagnosis_status = NOT_REQUESTED`, `diagnosis = null`. **Errores:** `422 INVALID_ANALYSIS_ID`, `404 ANALYSIS_NOT_FOUND`.

# 16. API-07 — Eliminar análisis

## `DELETE /api/v1/analyses/{analysis_id}`

**Propósito:** eliminar definitivamente el análisis activo y todos sus registros dependientes. No modifica otros análisis, aunque su archivo de origen sea idéntico.

### Respuesta de éxito — `204 No Content`

Sin cuerpo. La consulta posterior de ese UUID devuelve `404 ANALYSIS_NOT_FOUND`.

### Errores

- `422 INVALID_ANALYSIS_ID`: formato UUID inválido.
- `404 ANALYSIS_NOT_FOUND`: análisis no existe o ya fue eliminado.
- `409 DIAGNOSIS_IN_PROGRESS`: diagnóstico remoto en curso para ese análisis; por seguridad transaccional el MVP rechaza el borrado durante la invocación en lugar de generar una carrera entre borrado y escritura tardía.
- `500 PERSISTENCE_ERROR`: el borrado no pudo completarse; debe realizarse rollback sin eliminación parcial.

**Comportamiento de idempotencia:** múltiples `DELETE` no producen efectos adicionales; por diseño la segunda solicitud devuelve `404` y no `204`. Se ha elegido esta semántica para diferenciar claramente una eliminación nueva de un recurso ya inexistente.

---

# PARTE III — VALIDACIONES, FLUJOS Y PRUEBAS

# 17. Catálogo centralizado de códigos de error

| Código | HTTP | Se aplica a | Mensaje recomendado |
|---|---:|---|---|
| `MISSING_LOG_FILE` | 422 | Subida | Falta el archivo de logs obligatorio |
| `INVALID_FIELD` | 422 | Parámetros | Uno o varios parámetros son inválidos |
| `INVALID_ANALYSIS_ID` | 422 | Rutas | El identificador no es un UUID válido |
| `INVALID_PAGINATION` | 422 | Listados | Página o tamaño fuera de los límites |
| `INVALID_DATE_RANGE` | 422 | Historial | El rango de fechas es inconsistente |
| `LOG_FILE_TOO_LARGE` | 413 | Subida | El log supera el límite permitido |
| `CONTEXT_FILE_TOO_LARGE` | 413 | Subida | El Markdown supera el límite permitido |
| `UNSUPPORTED_LOG_EXTENSION` | 415 | Subida | Extensión de archivo de logs no admitida |
| `UNSUPPORTED_CONTEXT_EXTENSION` | 415 | Subida | El contexto debe ser `.md` |
| `INVALID_TEXT_ENCODING` | 415 | Subida | El archivo no está codificado en UTF-8 |
| `EMPTY_FILE` | 400 | Subida | El archivo está vacío o no contiene datos útiles |
| `AMBIGUOUS_LOG_FORMAT` | 422 | Subida | No es posible elegir un parser inequívocamente |
| `UNSUPPORTED_LOG_FORMAT` | 415 | Subida | No coincide con los perfiles admitidos |
| `FORMAT_MISMATCH` | 422 | Subida | El formato declarado no coincide con el contenido |
| `NO_VALID_EVENTS` | 422 | Subida | No se ha reconocido ningún evento válido |
| `ANALYSIS_NOT_FOUND` | 404 | Detalle/acciones | No existe análisis con ese identificador |
| `DIAGNOSIS_IN_PROGRESS` | 409 | IA/borrado | Hay un diagnóstico activo para el análisis |
| `AI_NOT_CONFIGURED` | 503 | IA | El proveedor de IA no está configurado |
| `AI_PROVIDER_UNAVAILABLE` | 503 | IA | El proveedor de IA no está disponible |
| `AI_INVALID_RESPONSE` | 502 | IA | El proveedor devolvió información no válida |
| `AI_TIMEOUT` | 504 | IA | El proveedor no respondió dentro del plazo |
| `PERSISTENCE_ERROR` | 500 | Escrituras | No fue posible completar la operación |
| `INTERNAL_ERROR` | 500 | Global | Se produjo un error interno no esperado |
| `ROUTE_NOT_FOUND` | 404 | Global (ADR-008) | La ruta solicitada no existe |
| `METHOD_NOT_ALLOWED` | 405 | Global (ADR-008) | Método HTTP no admitido en esta ruta |

No devolver valores internos de excepción, credenciales, paths temporales ni la respuesta textual completa del proveedor. La documentación OpenAPI deberá registrar las respuestas posibles por endpoint y usar un único `ErrorResponse` reutilizable.

# 18. Flujos de extremo a extremo y consistencia

## 18.1. Escenario A: Nginx sin Markdown

1. El usuario envía `access.log` con `format=AUTO` y sin contexto.
2. La detección confirma `NGINX_ACCESS`; cada línea válida produce un evento HTTP.
3. Los estados 2xx/3xx se clasifican como INFO, 4xx como WARN, 5xx como ERROR.
4. Python agrupa 404/500 por combinación de método, ruta normalizada y código.
5. Se guarda `context.provided=false`, `diagnosis_status=NOT_REQUESTED`.
6. El usuario puede consultar el informe; no se hizo ninguna llamada externa de IA.

## 18.2. Escenario B: Spring Boot con Markdown

1. Se suben `backend.log` y `application-context.md`.
2. Se procesan encabezados y stack traces Java multilínea; un stack trace cuenta como un evento.
3. Se normalizan niveles, se separan errores y se generan grupos con hashes estables dentro del análisis.
4. Se depuran líneas de muestra y texto Markdown; se guardan únicamente datos minimizados.
5. `POST /diagnose` envía estadísticas y contexto; la respuesta de IA referencia IDs reales de grupos.
6. El detalle mantiene exactamente los mismos totales antes y después de la solicitud de IA.

## 18.3. Escenario C: fallo de IA y reintento

1. Existe análisis procesado; `POST /diagnose` inicia llamada al proveedor.
2. El proveedor excede el timeout: respuesta `504 AI_TIMEOUT` y estado del diagnóstico `FAILED`.
3. `GET /analyses/{id}` y `/issues` siguen devolviendo datos válidos.
4. Un nuevo `POST /diagnose` sin `force` permite reintentar porque no existe diagnóstico completo.
5. Si tiene éxito, el estado pasa a `COMPLETED`; las métricas no cambian.

## 18.4. Escenario D: archivos con formato incorrecto

1. El usuario declara `format=JSON_LINES` para un log Nginx.
2. El parser explícito no encuentra registros compatibles.
3. Se responde `422 FORMAT_MISMATCH`; no se cambia silenciosamente al parser Nginx.
4. No se crea ningún análisis ni se guarda el archivo original.

# 19. Matriz de pruebas de aceptación

| ID | Tipo | Entrada/operación | Resultado verificable |
|---|---|---|---|
| AT-01 | API | Falta `log_file` | 422 `MISSING_LOG_FILE`; BD sin cambios |
| AT-02 | API | Log de 2 MiB exactos | Aceptado si contenido compatible |
| AT-03 | API | Log de 2 MiB + 1 byte | 413; sin archivo temporal retenido |
| AT-04 | API | Markdown de 20 KiB + 1 byte | 413 y rollback de la operación conjunta |
| AT-05 | Parser | Java: 1 encabezado + 3 líneas traza | 1 evento, 4 líneas físicas |
| AT-06 | Parser | Python traceback multilínea | Se asocia al ERROR original |
| AT-07 | Parser | Nginx con 200, 404, 500 | INFO=1, WARN=1, ERROR=1 |
| AT-08 | Parser | JSONL con `msg` y `severity` | Se normalizan los alias documentados |
| AT-09 | Parser | Archivo con 1 evento y 3 líneas huérfanas | Análisis completado con advertencia |
| AT-10 | Agrupación | 3 IDs variables en mismo patrón seguro | Un grupo, 3 ocurrencias |
| AT-11 | Agrupación | HTTP 401 y 500 en misma ruta | Grupos diferentes |
| AT-12 | Integridad | 20 eventos INFO + 3 WARN + 2 ERROR | `total_events=25`, `issue_events=5` |
| AT-13 | Integridad | 2 archivos idénticos | Dos análisis con UUID distintos |
| AT-14 | Contexto | Sin `.md` | IA genérica permitida, contexto `NOT_PROVIDED` |
| AT-15 | Contexto | `.md` con secreto detectable | Se elimina/redacta antes de BD y IA |
| AT-16 | Contexto | Markdown con enlace externo | No se descarga ningún recurso externo |
| AT-17 | IA | Solicitud sin diagnóstico previo | Una invocación externa simulada |
| AT-18 | IA | Segunda solicitud `force=false` | Devuelve caché; cero nuevas llamadas |
| AT-19 | IA | Solicitud `force=true` | Regenera y sustituye diagnóstico vigente |
| AT-20 | IA | Proveedor devuelve ID de grupo inexistente | 502; `status=FAILED` |
| AT-21 | IA | Timeout remoto | 504 y estadística inalterada |
| AT-22 | API | Dos diagnósticos concurrentes | Segundo devuelve 409, no duplicación |
| AT-23 | API | Historial vacío | 200 con `items=[]` y `total=0` |
| AT-24 | API | Página fuera de rango | 200 con array vacío |
| AT-25 | API | UUID inválido | 422 con error homogéneo |
| AT-26 | API | UUID bien formado inexistente | 404 `ANALYSIS_NOT_FOUND` |
| AT-27 | Persistencia | Fallo al insertar grupo | Rollback de análisis completo |
| AT-28 | Persistencia | Borrado de análisis | Ninguna dependencia huérfana |
| AT-29 | Seguridad | Log con prompt injection | El contenido nunca ejecuta herramientas ni altera reglas |
| AT-30 | Calidad | Report con más de 50 grupos | `issues_truncated=true`, total correcto |

Se deben crear fixtures sintéticos por perfil, tests de parsers y agrupación, pruebas HTTP con cliente de FastAPI, base SQLite temporal y mocks del proveedor de IA. No es aceptable que una prueba unitaria realice conexiones externas.

# 20. Trazabilidad con requisitos funcionales

| Bloque técnico | Requisitos funcionales relacionados | Evidencia esperada |
|---|---|---|
| API-01 y validaciones de ficheros | RB-001 a RB-011, RB-037 a RB-041 | Subida válida e inválida |
| `NormalizedLogEvent` | RB-012 a RB-023 | Fixtures de cuatro formatos |
| `issue_groups` y muestras | RB-024 a RB-031 | Conteos y huellas deterministas |
| `analysis_statistics` | RB-032 a RB-036 | Totales y temporalidad verificables |
| `analysis_contexts` | RB-037 a RB-044 | Contexto opcional y no ejecución |
| `ai_diagnoses`, API-05 | RB-045 a RB-054 | IA bajo demanda, validada, recuperable |
| Depuración y borrado | RB-055 a RB-061, RB-065 | Eliminación y minimización |
| Estados, transacciones, consulta | RB-062 a RB-067 | Atomicidad y consistencia |

Los números `RB-xxx` corresponden al documento funcional v1.0/v1.1. Si allí se modifican reglas, este anexo deberá revisarse antes de considerarse vigente.

# 21. Decisiones no funcionales y límites declarados

## 21.1. Rendimiento

El MVP acepta archivos de hasta 2 MiB y realiza procesamiento síncrono; no define un SLA público. Se recomienda instrumentar tiempos de lectura, parsing, normalización, escritura y diagnóstico, sin registrar el contenido sensible. La API debe responder a los errores de tamaño tan pronto como se detecten, sin leer todo el archivo en memoria.

## 21.2. Seguridad de despliegue

El MVP no dispone de autenticación ni autorización. **No debe desplegarse abierto a Internet**. Si posteriormente se publica, habrá que añadir identidad, permisos por análisis, rate limiting, cuotas, protección CSRF cuando corresponda, HTTPS, CORS restrictivo, controles de coste de IA y política de retención multiusuario.

## 21.3. Calidad del dato

El programa no inferirá una zona horaria faltante, no asumirá que un HTTP 404 demuestra un defecto y no inventará eventos para completar huecos. Las muestras y el Markdown pueden quedar parcialmente anonimizados. El diagnóstico no confirma causas raíz por sí solo.

## 21.4. Compatibilidad

Se mantiene un esquema JSON estable para el MVP; se recomienda utilizar DTOs de entrada/salida distintos de los modelos ORM. El proveedor de IA debe encapsularse en un cliente intercambiable; la documentación no obliga a contratar un modelo concreto.

# 22. Orden de implementación para GitHub Copilot

**Entrega 1 — Infraestructura y modelos.** Proyecto FastAPI; configuración; SQLite; SQLAlchemy; Alembic; tablas; integridad referencial; DTOs compartidos; excepciones homogéneas; tests de esquema.

**Entrega 2 — Parser multiformato.** Validación de archivos, detectores, parser de cuatro perfiles, eventos transitorios, tests de líneas multilínea/JSON/Nginx.

**Entrega 3 — Analizador y persistencia.** Normalización; grupos deterministas; estadísticas; redacción; transacción completa; creación, listado, detalle e incidencias; fixtures.

**Entrega 4 — Markdown e IA.** Recepción opcional; redacción y persistencia; proveedor configurable y simulado; contrato `DiagnosisDTO`; reintento/caché; errores controlados.

**Entrega 5 — Informe y cierre.** Report JSON; borrado; pruebas integrales; OpenAPI auto-generado; README y scripts de ejecución.

En cada entrega, Copilot deberá respetar el contrato existente y no añadir automáticamente nuevas entidades ni endpoints “por conveniencia”. Los cambios incompatibles se proponen primero en documentación y tests.

# 23. Checklist de conformidad antes de implementar

- [ ] Los siete endpoints están reflejados en OpenAPI con entradas, salidas y códigos de error.
- [ ] Todos los IDs públicos son UUID y todas las fechas operativas usan UTC.
- [ ] El Markdown es opcional, asociado solo a su análisis y no modifica estadísticas.
- [ ] Se conservan agregados y muestras depuradas, **no** logs completos ni eventos crudos.
- [ ] `sum(severity_counts) = total_events` para cualquier análisis válido.
- [ ] `SUM(issue_groups.occurrences) = issue_events`.
- [ ] FK y cascadas activas en cada conexión SQLite.
- [ ] La creación con datos inválidos no persiste análisis parcial.
- [ ] La regeneración IA reemplaza diagnóstico y no altera estadísticas.
- [ ] Los errores de proveedor no bloquean consultas o borrado posterior.
- [ ] No hay llamadas externas en tests unitarios.
- [ ] El despliegue inicial solo es local o de confianza.

# 24. Referencias oficiales y notas de vigencia

Fuentes técnicas consultadas para fundamentar las decisiones, sin sustituir la validación de versiones concretas al comenzar el desarrollo:

1. **FastAPI — Request Forms and Files:** https://fastapi.tiangolo.com/tutorial/request-forms-and-files/ (subidas multipart con `UploadFile` y `Form`).
2. **FastAPI — Handling Errors:** https://fastapi.tiangolo.com/tutorial/handling-errors/ (errores HTTP y handlers).
3. **SQLAlchemy 2.0 — SQLite dialect:** https://docs.sqlalchemy.org/en/20/dialects/sqlite.html (consideraciones del dialecto y claves foráneas).
4. **SQLite — Foreign Key Support:** https://www.sqlite.org/foreignkeys.html (necesidad de activar la integridad referencial por conexión).
5. **Pydantic — Models:** https://docs.pydantic.dev/latest/concepts/models/ (validación y serialización de modelos).
6. **OpenAI — Structured Outputs:** https://developers.openai.com/api/docs/guides/structured-outputs (respuesta conforme a esquema; verificar compatibilidad del modelo seleccionado).
7. **RFC 9110 — HTTP Semantics:** https://www.rfc-editor.org/rfc/rfc9110.html (semántica de estados y métodos HTTP).
8. **Documento funcional propio:** `LogAnalyzer_AI_Documento_Funcional_v1_1_Visual.docx` (definición del producto y RB-001 a RB-067).

---

**Cierre documental.** Este anexo fija un diseño relacional coherente con el MVP y un contrato REST suficientemente concreto para desarrollar con GitHub Copilot. Las interfaces y estructuras aquí documentadas deben verificarse con tests antes de presentar la implementación como terminada. Los ejemplos JSON son muestras sintéticas y pueden abreviar colecciones extensas, pero no autorizan a omitir campos obligatorios del contrato real.
