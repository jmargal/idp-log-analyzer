---
name: Documentation integrity
description: Mantener documentación Markdown, ADR, plan, trazabilidad y ejemplos consistentes con el contrato del MVP.
applyTo: "docs/**/*.md"
---
# Documentación

- Mantener documentación y ADR en español; campos públicos, rutas y nombres de tecnología idénticos al anexo.
- Los dos documentos originales `01-funcional` y `02-tecnico/LogAnalyzer_AI_Modelo_Datos_y_API_v1_0.md` son **referencias normativas históricas**: no reescribir silenciosamente. Proponer CR/ADR para cambios.
- No declarar una función implementada si no hay código/tests. Diferenciar "propuesto", "en progreso" y "probado".
- Al cambiar contrato afectado, actualizar especificación acordada, ejemplos, tests y tablero en una tarea de integración.
- Referencias relativas Markdown válidas, sin vincular secretos, URLs de bases privadas ni capturas sensibles.
