# Orden de trabajo para un agente o sesión

```text
TASK-ID:
OBJETIVO exacto:
DEPENDENCIAS ya completadas:
BASE-COMMIT y rama/worktree (si aplica):
FUENTES obligatorias (documentos/secciones/RB/API):
CONTRATOS de entrada/salida congelados:
RUTAS que puede modificar:
RUTAS que NO debe modificar:
TESTS que debe añadir:
COMANDOS para validar:
CRITERIOS de salida:
NO OBJETIVOS / prohibiciones:
FORMATO de handoff esperado:
```

## Instrucciones para el coordinador

1. Rellena TODO lo que esté disponible antes de delegar. No inventes commit, no encargues interfaces pendientes.
2. Da a cada agente una tarea con una sola responsabilidad y archivos excluyentes.
3. Para investigación/revisión, delega a agentes solo lectura y exige un informe, no código.
4. Para escritura concurrente, asigna worktree separado y propietario único; integrar y ejecutar pruebas globales secuencialmente.
5. Usa [HANDOFF_TEMPLATE](../docs/04-plan/HANDOFF_TEMPLATE.md) como resultado obligatorio.
