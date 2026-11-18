# Formato obligatorio de entrega entre agentes

Copiar esta plantilla al resumen de cada tarea. Se usa cuando un agente devuelve trabajo al orquestador o cuando se integra un worktree.

## Identidad
- **TASK-ID / hito:**
- **Alcance autorizado:**
- **Branch/worktree/base commit (si existe):**
- **Archivos modificados:**
- **Archivos fuera de alcance tocados:** ninguno / explicar y justificar.

## Contrato y decisiones
- **RB/CU/API/ADR afectados:**
- **Contratos congelados respetados:** sí/no, evidencia.
- **Supuestos nuevos:**
- **Cambios de contrato propuestos (NO aplicados):**

## Pruebas verificables
| Comando real ejecutado | Resultado | Observaciones |
|---|---|---|
| `python -m pytest ...` | | |
| `python -m ruff check ...` | | |
| `python -m mypy ...` (si configurado) | | |

**No probado / por qué:**

## Revisión de seguridad
- ¿Se almacenan logs o Markdown sin depurar? **No**, o bloquear.
- ¿Salieron llamadas externas desde los tests? **No**, o bloquear.
- ¿Hay credenciales o PII en fixtures/diffs/logging? **No**, o bloquear.
- ¿Se añaden dependencias? Justificar.

## Resultado
- **Qué funciona ahora:**
- **Qué falta / riesgos:**
- **Pasos para reproducir:**
- **Qué aprendimos de Python:**
- **Recomendación: merge / cambios solicitados / bloquear.**
