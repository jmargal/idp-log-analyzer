---
name: SQLAlchemy SQLite persistence
description: Restricciones y tests de SQLAlchemy/Alembic, repositorios y relaciones en SQLite para LogAnalyzer AI.
applyTo: "app/db/**/*.py"
---
# Persistencia

- Fuente de verdad: `docs/02-tecnico/LogAnalyzer_AI_Modelo_Datos_y_API_v1_0.md` + `ESQUEMA_SQL_REFERENCIA.md`.
- Exactamente siete tablas del MVP; no crear `log_events`, users o raw_files. SQLite con tipos/PK/FK/CHECK/UNIQUE/índices equivalentes.
- PRAGMA `foreign_keys=ON` **en cada conexión**, no solo al crear BD. Comprobar mediante tests.
- Un análisis completo tiene exactamente `analysis_statistics`; escritura en una sola transacción; error intermedio → rollback.
- DELETE físico sobre analyses provoca cascadas completas; hasta 3 samples por grupo, claves únicas y rangos.
- No persistir log original/stack completo ni Markdown sin sanitizar; muestras de grupos de tamaño limitado.
- No ejecutar SQL de referencia y migración inicial juntos contra la misma base. Alembic es fuente de instalación/evolución.
- Evitar consultas n+1 en listados, filtros SQL seguros y transacciones de diagnóstico con control de concurrencia.
