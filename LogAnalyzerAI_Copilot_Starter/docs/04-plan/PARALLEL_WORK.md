# Estrategia de trabajo paralelizado sin conflictos

## Advertencia importante

La existencia de `.github/agents` o `.github/skills` **no inicia por sí misma varios procesos**. La disponibilidad de subagentes, agentes en background, worktrees y sesiones simultáneas depende de la edición/harness/modelo de VS Code y Copilot. El coordinador debe identificar qué herramientas existen, pedir confirmaciones necesarias y no fingir paralelismo. Si faltan, ejecutar la **misma matriz secuencialmente**.

**Dos técnicas diferentes:** los **subagentes** aportan aislamiento de contexto y pueden ejecutar investigaciones/revisiones en paralelo cuando está habilitado; **NO garantizan aislamiento de ficheros**. Los **Git worktrees** crean directorios separados para ediciones concurrentes. Para varios escritores, **preferir worktrees** (o ramas en clones separados).

## Política de concurrencia

1. Prohibido iniciar edición concurrente de los mismos archivos, DTOs compartidos, migraciones, `pyproject.toml`, `.github/copilot-instructions.md` o documentos normativos.
2. La etapa que define **interfaces compartidas** se realiza de forma serial por un responsable.
3. Cada tarea paralela tiene **lista positiva de rutas permitidas**, lista negativa de rutas prohibidas y resultado verificable. Los cambios fuera del límite se devuelven a integración para revisión.
4. Todos los cambios se basan en el mismo commit de contratos congelados. Si cambian los contratos, informar a todos los agentes; detener/integrar nuevas interfaces.
5. Los tests de una rama son necesarios pero no suficientes: tras cada integración ejecutar smoke + tests afectados; tras un conjunto, suite completa.
6. No compartir `.env` real; los worktrees pueden acceder a secretos externos si los permisos lo permiten. El aislamiento de código **no es sandbox**.
7. Cada agente comunica qué archivos tocó, qué comandos ejecutó, resultado, riesgos y commit/branch (cuando haya Git).

## Secuencia recomendada

### Etapa A: M0 — estrictamente secuencial

Agente orquestador instala herramientas, define estructura y configuración. Un revisor solo lectura puede revisar las especificaciones en paralelo; nadie más edita el arranque.

### Etapa B: M1 — cuatro parsers en paralelo tras C1/C2

| Agente/tarea | Escribe solo | Lee | No toca |
|---|---|---|---|
| B1 Spring | `app/parsers/spring_boot.py`, `tests/unit/parsers/test_spring_boot.py`, fixtures propios | `domain/events.py`, `parsers/base.py` | Otros parsers, tablas, routes |
| B2 Python | `app/parsers/python_logging.py`, tests y fixtures propios | Contratos comunes | Otros parsers, SQL |
| B3 Nginx | `app/parsers/nginx_access.py`, tests y fixtures propios | Contratos comunes | Otros parsers, API |
| B4 JSON Lines | `app/parsers/json_lines.py`, tests y fixtures propios | Contratos comunes | Otros parsers, configuración global |
| Revisor | Ningún archivo | Todo | Cualquier escritura |

**Integrador único:** `parsers/detector.py`, imports `__init__`, `ParserRegistry`, rutas de fixtures compartidas y tests cruzados.

### Etapa C: M2 — análisis, seguridad y persistencia

| Rama | Archivos de propiedad | Dependencia |
|---|---|---|
| C1 Motor determinista | `app/services/grouping.py`, `statistics.py`, tests propios | Eventos C1, huella C3 |
| C2 Saneado e ingestión segura | `app/security/*`, tests de privacidad propios | Límite bytes y modelos acordados |
| C3 ORM y repositorios | `app/db/*`, `alembic/*`, tests de SQLite | Tablas contractuales y C4 |

**Integrador:** `app/services/analysis_service.py` y tests transaccionales; no se puede integrar antes de que cada componente tenga tests.

### Etapa D: M3–M4 — API y proveedor IA

| Rama | Propiedad | Comentarios |
|---|---|---|
| D1 API determinista | `app/api/routes/analyses.py` y tests HTTP sin IA | DTOs compartidos congelados; coordinador controla router único |
| D2 IA | `app/ai/*`, tests IA/provider/fake | Sin editar rutas ni modelos SQL |
| D3 Documentación/revisión | `docs/` de implementación y tests de contrato opcionales | No alterar normativos sin ADR |

**Integrador:** conecta ruta `/diagnose`, estado en DB y respuesta; sólo integrador toca puntos compartidos. No empezar M4 de forma que rompa tests API de M3.

### Etapa E: M5 — revisiones en paralelo read-only

Tres roles pueden inspeccionar el mismo commit en paralelo: correctitud funcional, seguridad/privacidad e integridad API/DB. **Solo el integrador** aplica correcciones, evitando diffs contrapuestos.

## Ejemplo de órdenes de trabajo para sesiones/worktrees

Un agente recibe:

```text
TASK-ID: B3-NGINX
BASE-COMMIT: <hash de contratos congelados>
OBJETIVO: implementar solo parser Nginx combined
PERMITIDO: app/parsers/nginx_access.py; tests/unit/parsers/test_nginx_access.py; tests/fixtures/nginx_*.log
PROHIBIDO: app/domain/*; app/parsers/base.py; app/db/*; app/api/*; docs/02-tecnico/*
FUENTES: RB-017/018/019/020/023, contrato C1/C2, matriz de pruebas
TESTS: python -m pytest tests/unit/parsers/test_nginx_access.py -q
ENTREGA: resumen de diffs, tests ejecutados, casos no cubiertos, riesgos, commit/rama
```

No reemplazar `<hash>` por un commit inventado. Si no existe Git aún, el orquestador inicializa el repositorio en M0, realiza un commit de estado y asigna tareas desde ese punto.

## Integración de varias ramas

1. Asegurar que contratos base no cambiaron.
2. Revisar diff (también archivos nuevos no rastreados), lista de rutas permitidas y tests.
3. Integrar **una rama por vez** a la rama principal de integración; resolver conflictos con criterio del contrato, nunca aceptar ambos cambios a ciegas.
4. Ejecutar pruebas por área + suite global. Registrar fallos reales y responsables.
5. Actualizar [TASK_BOARD](TASK_BOARD.md); documentar interfaces nuevas y devolver feedback al agente.

## Métricas de eficiencia útiles

- **Throughput útil:** tareas cerradas con pruebas, no número de líneas generadas.
- **Retrabajo:** cambios revertidos por violación de contrato.
- **Estabilidad:** número de fallos regresivos por integración.
- **Contexto:** cada agente solo necesita su tarea, contrato relevante, reglas y tests.
- **Coste:** subagentes paralelos pueden consumir más tokens/créditos; no lanzar revisiones redundantes.

## Fallback secuencial

Cuando el harness no permita worktrees/múltiples sesiones, ejecutar B1→B2→B3→B4 y C1→C2→C3 con **los mismos límites y gates**. La planificación no pierde valor: elimina solapamientos y reduce el contexto necesario por paso.
