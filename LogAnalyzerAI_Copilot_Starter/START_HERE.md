# START HERE — Guía práctica para el propietario del proyecto

## Perfil y objetivo

Este proyecto se ha diseñado para un desarrollador con experiencia previa en APIs Java/Spring y JavaScript, pero que empieza desde cero con **Python**. Copilot es un colaborador para implementar; **comprender el resultado** sigue siendo un criterio de aceptación.

## Estado actual

- Hay especificaciones y reglas preparadas: **sí**.
- Hay proyecto Python, entorno virtual, modelos SQLAlchemy, migraciones o endpoints: **todavía no**.
- Está contratado/configurado un proveedor IA: **no se presupone**.
- Se han ejecutado tests de aplicación: **imposible antes de generar código**.
- El `ESQUEMA_SQL_REFERENCIA.md` es un diseño, no una migración aplicada.

## Primera sesión en VS Code

1. Instala una versión estable de Python compatible con **Python 3.11+**, VS Code, la extensión Python y GitHub Copilot Chat.
2. Copia esta carpeta en una carpeta nueva, incluyendo `.github` (oculta en algunos exploradores de archivos).
3. Abre la carpeta raíz en VS Code. Selecciona el intérprete Python cuando se haya creado `.venv`.
4. Pega [00_PROMPT_INICIAL.md](00_PROMPT_INICIAL.md) en Copilot Chat en modo agente.
5. Solicita que lea `README`, `AGENTS`, instrucciones globales, documentos de origen y `ROADMAP` **antes** de modificar nada.
6. Revisa el resumen de entendimiento y el plan. Autoriza solo `M0` y después `M1` según prioridades; no ordenar "hazlo todo".
7. Cuando el agente cree código, exige ejecución de `pytest`, `ruff`, `mypy` si se configuró, y prueba manual por Swagger. Si alguna herramienta no existe todavía, no debe afirmar que se ejecutó.

## Secuencia de aprendizaje mínima

| Concepto Python | Analogía útil | Dónde aparecerá |
|---|---|---|
| `venv` y `pyproject.toml` | Aislamiento/dependencias de un proyecto Maven/npm | Arranque M0 |
| `dataclass`, tipos y `Enum` | POJOs/DTOs y enums | Eventos normalizados |
| `pydantic.BaseModel` | Bean validation + DTOs | API y diagnóstico |
| `FastAPI` routers/dependencies | Controller + inyección de dependencias | HTTP |
| `SQLAlchemy` + Alembic | JPA y migraciones | Persistencia |
| `pytest` y fixtures | JUnit/Mockito | Todos los módulos |
| `re`, `datetime`, `Counter` | Patrones, fechas y agrupaciones | Parser/analizador |
| `httpx` o SDK de proveedor | Cliente Feign/REST | Cliente IA |

## Validación humana tras cada entrega

Solicita al agente una explicación de 5 minutos: (1) qué cambió; (2) por qué el diseño respeta los contratos; (3) qué alternativas descartó; (4) cómo ejecutar tests y reproducir un caso; (5) qué queda fuera. Si no puedes seguir la explicación, pide simplificar el diseño **sin** ampliar alcance.

## Paralelismo sin problemas

El paralelismo no significa poner varios agentes a editar `main.py` o `models.py` al mismo tiempo. Primero congela los contratos del `NormalizedLogEvent`, DTOs y bases de datos; después divide por módulos con **propietarios de archivos distintos**. Utiliza worktrees de Git cuando haya varias sesiones editando; son preferibles a modificar la misma carpeta. Consulta [PARALLEL_WORK.md](docs/04-plan/PARALLEL_WORK.md).

## Acciones que requieren revisión expresa

- Añadir paquetes que no estén justificados por el alcance.
- Realizar peticiones reales de IA con coste.
- Hacer cambios incompatibles en endpoints/DTOs/SQL.
- Borrar/modificar documentación normativa.
- Exponer servidor a `0.0.0.0`, subir secretos o publicar el repositorio con datos no sintéticos.

## ¿Qué entregar a otra persona?

Para una presentación no técnica: `docs/01-funcional`. Para un desarrollador: `docs/01-funcional`, `docs/02-tecnico` y `docs/03-arquitectura`. Para Copilot: **el repositorio completo**.
