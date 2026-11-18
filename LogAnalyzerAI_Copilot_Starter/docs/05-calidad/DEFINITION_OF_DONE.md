# Definition of Done (DoD) y gates de integración

Una tarea **no está terminada** solo porque Copilot haya generado código o comunicado que "parece correcto".

## DoD mínimo para cualquier cambio

- [ ] Código dentro de las rutas propiedad de la tarea, sin modificaciones sorpresa a contratos.
- [ ] Referencias RB/CU/API documentadas en descripción del cambio.
- [ ] Tests relevantes añadidos o actualizados, con al menos un escenario adverso.
- [ ] Tests ejecutados localmente, resultados reales comunicados; si no se ejecutan, motivo explícito.
- [ ] Linter/formatter ejecutados donde están configurados; sin suprimir warnings arbitrariamente.
- [ ] Validación de errores: HTTP uniformes, sin stack traces sensibles en salida.
- [ ] Código tipado razonablemente y fácil de explicar, sin abstracciones vacías.
- [ ] Logs de aplicación y Markdown tratados como entradas no confiables.
- [ ] No hay claves, tokens reales, información personal ni archivos grandes en commits.
- [ ] Dependencias nuevas justificadas y documentadas.
- [ ] README/documentación relevante alineados; no se alteró contrato público sin ADR y aprobación.
- [ ] El responsable entrega un informe usando [HANDOFF_TEMPLATE](../04-plan/HANDOFF_TEMPLATE.md).

## Gate especial para parsers

- [ ] Reconstrucción multilínea correcta en Java/Python.
- [ ] `line_start`/`line_end` e `unparsed_lines` coherentes.
- [ ] No inventa zona horaria ni eventos.
- [ ] Ficheros ambiguos/rechazados probados.

## Gate especial para base de datos

- [ ] FKs activadas en cada conexión SQLite.
- [ ] Migraciones Alembic crean las siete tablas contractuales desde BD vacía.
- [ ] Unique/CHECK/indexes/cascadas según referencia.
- [ ] No hay tabla `log_events` ni columnas de raw log.
- [ ] Rollback probado si falla escritura de una rama.

## Gate especial para IA

- [ ] No hay llamada externa en ingestión ni tests offline.
- [ ] Contexto Markdown es opcional; solo interpretación, no parsing.
- [ ] Prompt contiene datos depurados limitados y bien delimitados.
- [ ] Referencias `evidence_group_ids` comprobadas contra BD.
- [ ] `force=false`, `force=true`, `IN_PROGRESS` y `FAILED` con pruebas.
- [ ] Error de IA no afecta stats, grupos ni consulta posterior.

## Gate final de MVP

- [ ] Los **siete endpoints** se corresponden con el anexo y aparecen en OpenAPI.
- [ ] Cuatro formatos con fixtures positivas, negativas y warnings parciales.
- [ ] Carga sin y con Markdown, resumen+issues+report, diagnóstico fake y DELETE E2E.
- [ ] Estadísticas/agrupaciones deterministas cumplen todos los invariantes.
- [ ] README explica cómo levantar proyecto en localhost y configurar `.env` sin publicar credenciales.
- [ ] Las limitaciones de seguridad se explican claramente: MVP local, redacción imperfecta, hipótesis de IA no son causa confirmada.

**Fuera de DoD:** demostrar que un modelo de IA real tiene siempre razón; desplegar en Internet sin controles de seguridad; cobertura 100% a costa de tests sin valor.
