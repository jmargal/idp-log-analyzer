---
name: loganalyzer-quality-gate
description: Revisar cumplimiento de contratos y pruebas del hito antes de integrarlo.
agent: agent
---
Evalúa el estado actual de la rama frente al [anexo técnico](../../docs/02-tecnico/LogAnalyzer_AI_Modelo_Datos_y_API_v1_0.md), [matriz de pruebas](../../docs/05-calidad/TEST_STRATEGY.md), [seguridad](../../docs/06-seguridad/SECURITY_AI.md) y [DoD](../../docs/05-calidad/DEFINITION_OF_DONE.md). Inspecciona cambios y tests, ejecuta lo que esté configurado; reporta fallos, desviaciones y evidencias reales. No modifiques contratos ni declares aprobado un hito con tests no ejecutados.
