---
name: sqlite-persistence
description: Construir, revisar y probar persistencia de siete tablas SQLite con SQLAlchemy 2.x, Alembic, FK/cascadas, repositorios y transacciones. Usar al crear modelos, migraciones, listados o al auditar inconsistencias.
---
# Skill: persistencia SQLite

1. Lee anexo Parte I y `ESQUEMA_SQL_REFERENCIA.md`. Deriva una matriz tabla→modelo→restricción→test.
2. Modela **exactamente** `analyses`, `analysis_statistics`, `analysis_contexts`, `issue_groups`, `issue_samples`, `analysis_warnings`, `ai_diagnoses`.
3. IDs públicos UUID canónicos texto; índices compuestos del contrato; FK y cascadas activas `PRAGMA foreign_keys=ON` por cada conexión.
4. Separa models ORM y schemas Pydantic. No difundir sesiones entre peticiones ni importar FastAPI dentro del repositorio.
5. Crea migración inicial Alembic desde BD vacía. Evita doble creación con esquema SQL manual. Verifica `upgrade` desde cero.
6. Define un commit transaccional del análisis completo; fuerza un fallo intermedio para demostrar rollback.
7. Prueba eliminación en cascada de las seis dependencias y unicidad fingerprint por análisis, sample order, estado diagnosis y checks.
8. Prueba paginación con orden estable y filtros; no consultas SQL concatenadas. Test no usa DB real del usuario.

## Prohibiciones

No tabla de raw logs ni eventos; no guardar muestras sin depurar; no cambiar siete entidades unilateralmente; no borrar fixtures para pasar tests.

## Resultado

Migración reproducible, modelo SQLAlchemy que respeta esquema, tests de integridad y explicación de transacciones.
