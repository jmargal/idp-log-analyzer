---
name: Test-driven verification
description: Tests pytest, fixtures, determinismo y prohibición de dependencias externas durante la validación.
applyTo: "tests/**/*.py"
---
# Testing

- Testea reglas RB concretas y contrato público del anexo, no detalles accidentales de implementación.
- `pytest` fixtures y `tmp_path` para BD/archivos; proveedor IA fake; mock de HTTP externo. Sin internet ni credenciales.
- Fixture pequeña con oráculo preciso y sintética. Ver `docs/05-calidad/TEST_DATA_MATRIX.md`.
- Casos positivos, negativos, frontera (2 MiB+1, 20 KiB+1), errores parciales y seguridad.
- Comprobar invariantes `sum(severity_counts)==total_events`, `sum(occurrences)==issue_events`, sin filas a medio guardar.
- Al probar IA: caché, force, referencias de grupos inexistentes, prompt injection y fallo del proveedor sin alterar estadísticas.
- No borrar, saltar o debilitar tests para que "pasen". Ejecutar y comunicar comandos/salidas reales.
