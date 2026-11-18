---
name: Python core conventions
description: Convenciones de código Python, tipado y estructura que aplicar al implementar módulos Python de LogAnalyzer AI.
applyTo: "**/*.py"
---
# Python del proyecto

- Utiliza Python >=3.11 y anotaciones de tipos en funciones públicas y modelos. Prefiere `pathlib`, `datetime`, `enum`, `dataclasses`, `collections` y `re` de la biblioteca estándar cuando basten.
- No traduzcas diseños Java literalmente: evita interfaces vacías, getters innecesarios, servicios singleton mutables y capas redundantes.
- Usa `datetime` con/ sin timezone de forma explícita. No asignar UTC a timestamp naive procedente de logs; timestamps operativos creados por API en UTC.
- Preferir funciones puras en parsing, agrupación y estadísticas. No acceder a archivos/BD/red desde la lógica de dominio.
- No utilizar variables globales mutables para resultados, estado de diagnóstico o sesiones SQLite.
- Evitar `except Exception` salvo un boundary de entrada externo que capture de forma limitada, registre un error seguro y propague un tipo de error propio; no silenciar fallos.
- Mantener nombres snake_case, clases PascalCase, constantes MAYÚSCULAS; docstrings breves en módulos públicos, documentar invariantes y ejemplos de casos límite.
- No cargar archivos ilimitados en memoria. Si se leen bytes completos, primero imponer tamaño máximo y liberar recursos; el límite MVP es pequeño y controlado.
- Añadir tests y ejecutar comandos establecidos en `DEFINITION_OF_DONE.md`.
