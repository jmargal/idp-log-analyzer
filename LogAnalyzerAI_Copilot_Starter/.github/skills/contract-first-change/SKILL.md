---
name: contract-first-change
description: Revisar requisitos, reglas de negocio, modelos de eventos, DTOs y contratos REST antes de cambiar interfaces o resolver discrepancias. Usar al definir C1–C6, modificar schemas, endpoints o estructura SQL.
---
# Skill: cambio guiado por contratos

1. Encuentra el requisito exacto en `docs/01-funcional` (RB/CU) y la sección API/SQL del `docs/02-tecnico`.
2. Clasifica si es **cambio interno compatible** o **cambio externo**; para externo exige CR/ADR y autorización.
3. Propón interfaz explícita: nombres, tipos, nullability, errores, fechas, valores enum y ejemplos.
4. Establece al menos dos tests contractuales: caso nominal y borde/error. Añade aserciones de invariantes de `CONTRACT_FREEZE.md`.
5. Congela la interfaz y registra `ADR-XXX`; notifica a tareas/ramas que dependan de ella antes de empezar paralelo.
6. Implementa consumidor y proveedor de la interfaz por separado, sin dejar dos declaraciones incompatibles.
7. Ejecuta tests contractuales, valida OpenAPI/migración según alcance y compara diffs del contrato.
8. Si hay contradicción no resuelta, no elegir al azar: documenta alternativas y su efecto en compatibilidad.

## Qué NO hace esta skill

No autoriza nuevas rutas, tablas, estado de negocio ni frameworks; no modifica especificaciones históricas sin aprobación humana.

## Resultado

Documento de interfaz aceptada, tests, archivos afectados, número ADR y confirmación de estabilidad para paralelizar.
