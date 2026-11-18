---
name: qa-and-integration
description: Revisar entregas de agentes, fusionar worktrees de manera segura, ejecutar tests/linters y auditar alineación entre reglas funcionales, SQL y API. Usar antes de cerrar una tarea, integrar ramas o declarar completado un hito.
---
# Skill: QA e integración de entregas

1. Exigir `HANDOFF_TEMPLATE` con TASK-ID, rutas, contratos, tests realmente ejecutados y riesgos.
2. Revisar diff contra **lista de archivos permitidos** y comprobar que no hay sorpresas, secretos, logs reales o dependencias nuevas sin justificar.
3. Comparar comportamiento con RB y DTO/API; inspeccionar casos negativos y errores homogéneos. Revisor de seguridad read-only puede trabajar en paralelo.
4. Integrar una rama/worktree a la vez, resolver conflictos explícitamente; no mezclar dos migraciones o dos cambios en contratos compartidos.
5. Ejecutar tests afectados, luego suite y lint en rama integrada. Si falla, reparar antes de integrar siguiente dependencia.
6. Comprobar invariantes: contadores, grupos, FK/cascade, Markdown opcional, IA no automática, caché y resistencia a proveedor fallido.
7. Actualizar `TASK_BOARD` solo cuando hay evidencia. Documentar problemas reales, sin calificarlos como "resueltos" si no hay prueba.
8. Cerrar con explicación concisa para el propietario: qué cambió, cómo correrlo, qué aprendió de Python, riesgos y siguiente tarea.

## Resultado

Decisión merge/retener/rechazar con evidencia, no una aprobación automática sin ejecución.
