# Glosario, trazabilidad y guía de consulta

## Conceptos

| Término | Definición contractual |
|---|---|
| Análisis | Resultado de exactamente un log subido y un contexto MD opcional. |
| Línea física | Línea del archivo. Un evento Java/Python puede ocupar varias líneas. |
| Evento | Unidad lógica que el parser reconoce; no se almacena una tabla de eventos. |
| Incidencia | Evento WARN, ERROR o CRITICAL que participa en grupos. |
| Grupo | Conjunto determinista de incidencias equivalentes **dentro del mismo análisis**. |
| Fingerprint | Huella versionada que identifica un patrón, no una prueba de causa raíz. |
| Warning de análisis | Aviso de parsing/calidad, **no** nivel WARN de un evento. |
| Contexto MD | Información técnica opcional, depurada, asociada a un análisis y no vinculante como instrucción. |
| Diagnóstico | Interpretación externa opcional; no modifica datos medidos. |
| Fake AI | Proveedor simulado y determinista para pruebas offline. |
| Worktree | Copia de trabajo Git aislada para cambios concurrentes; no sandbox de seguridad. |
| Subagente | Agente con contexto acotado; no implica directorio aislado ni permisos independientes. |

## Matriz trazabilidad por módulo

| Módulo | Reglas funcionales aproximadas | Endpoint(s) | Pruebas |
|---|---|---|---|
| Ingestión | RB-001..007, 037..041 | POST analyses | file validation |
| Detección/parsers | RB-008..023 | POST analyses | parsers fixtures |
| Grupos/estadísticas | RB-024..036 | GET details/issues/report | invariants |
| Contexto | RB-037..044 | POST analyses, POST diagnose | MD with/without |
| Diagnóstico IA | RB-045.. (ver fuente) | POST diagnose, GET report | fake, errors, cache |
| Persistencia/borrado | RB-058.. (ver fuente) | todos, DELETE | SQLite cascade |
| Seguridad | RB-052.. (ver fuente) | uploads + diagnosis | PII/injection |

Las bandas de RB son ayudas de navegación, **no sustituyen la lectura de los IDs precisos** en [el documento funcional](../01-funcional/LogAnalyzer_AI_Especificacion_Funcional_v1_0.md) para cada test o cambio.

La trazabilidad precisa RB → prueba está en [traceability.json](../../../LogAnalyzerAI_Quality/traceability.json) y se consulta en el panel **Matriz requisito → prueba** de la [consola de calidad](../../../LogAnalyzerAI_Quality/README.md#matriz-requisito--prueba), que ejecuta las pruebas enlazadas y marca cada RB como verificada, fallida, manual o con traza rota.

## Índice rápido de decisiones frecuentes

- Formato e ingestión: RB-001..023 + API-01.
- Agrupación conservadora: RB-024..031 + DTO `IssueGroup`.
- Temporal/HTTP: RB-019/020/023/032..036.
- Markdown: RB-037..044 + `analysis_contexts`.
- IA: bloque RB-045+ + `DiagnosisDTO` + API-05.
- Base de datos: anexo Parte I + `ESQUEMA_SQL_REFERENCIA.md`.
- Respuestas/errores: anexo secciones 8–16 y catálogo de error.
