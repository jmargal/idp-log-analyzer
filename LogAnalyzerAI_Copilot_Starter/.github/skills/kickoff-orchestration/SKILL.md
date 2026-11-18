---
name: kickoff-orchestration
description: Coordinar el inicio del proyecto LogAnalyzer AI desde una carpeta documental vacía, planificar etapas, congelar interfaces y preparar tareas independientes para GitHub Copilot. Usar en bootstrap, inicio de hito o delegación a subagentes.
---
# Skill: inicio y orquestación

## Cuando usar

Primer prompt, cambio de hito o cuando el usuario pida máxima eficiencia/parallelismo. El primer objetivo es **reducir incertidumbre y solapamiento**, no producir el máximo código.

## Procedimiento

1. Lee `README.md`, `AGENTS.md`, `.github/copilot-instructions.md`, especificaciones originales, `CONTRACT_FREEZE.md`, `ROADMAP.md` y `TASK_BOARD.md`.
2. Verifica existencia real de archivos de código, intérprete Python, Git, herramientas de tests y capacidades de worktrees/subagentes. No asumir que hay algo implementado.
3. Identifica hito desbloqueado y contratos C1..C6 pendientes. No delegar componente dependiente de contrato no fijado.
4. Presenta plan corto: objetivo, archivos nuevos, interfaces, tests, riesgo, orden, tareas paralelas seguras, tareas seriales y quién integra.
5. Para cada tarea crea orden con `templates/AGENT_WORK_ORDER_TEMPLATE.md` y rutas exclusivas.
6. Ejecuta un solo bloque acotado; si hay paralelo disponible, usa worktrees cuando varios agentes editen, o subagentes solo-lectura para investigaciones independientes.
7. Exige informe usando `docs/04-plan/HANDOFF_TEMPLATE.md`, integra uno por vez y ejecuta tests globales.
8. Actualiza `TASK_BOARD.md` **solo** con evidencia real. Informa al usuario de decisiones de Python y siguientes tareas.

## Reglas para no desperdiciar tokens/créditos

- No pasar 100 páginas de documentación en cada prompt: identifica secciones mínimas y remite a rutas.
- No delegar dos agentes que reescriban `models.py`, `base.py`, API router o migración simultáneamente.
- No lanzar 8 subagentes a contestar la misma pregunta. Prefiere 2–4 tareas verdaderamente independientes.
- No realizar nuevas búsquedas online para conceptos ya resueltos en requisitos; consultar docs oficiales solo cuando exista incertidumbre de versión.
- Si algo falla, reparar el bloque actual, no regenerar todo el repositorio.

## Entrega esperada

Resumen de contexto; plan, matriz RACI/ownership, tests a ejecutar, dependencias que bloquean paralelo y primera siguiente acción.
