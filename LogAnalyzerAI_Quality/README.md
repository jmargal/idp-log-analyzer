# LogAnalyzer AI · Consola de calidad

Frontal local para ejecutar únicamente comprobaciones predefinidas del backend y del frontal:

- pruebas del backend;
- cobertura Python con `pytest-cov`;
- Ruff y mypy;
- pruebas y comprobación sintáctica del frontal;
- gráficos de cobertura por módulo;
- medición local de rendimiento con gráficos por fixture.

La consola escucha solo en `127.0.0.1`. No acepta comandos arbitrarios, no expone archivos del repositorio y rechaza peticiones POST con un origen ajeno. Sus informes se guardan en `reports/`.

## Preparación

Instala primero el entorno del backend:

```powershell
cd C:\idp\LogAnalyzerAI_Copilot_Starter
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

## Arranque

```powershell
cd C:\idp\LogAnalyzerAI_Quality
npm start
```

Abre <http://127.0.0.1:5174/>.

El panel conserva los KPI de cobertura, número de fixtures, última ejecución y
tiempo medio. También muestra cobertura por módulo, barras de rendimiento e
historial de la sesión. Al terminar cada comprobación aparece un resumen legible
con estado, duración, pasos completados y métricas principales; la salida técnica
queda disponible en un bloque expandible. Backend y frontal no necesitan estar arrancados para
ejecutar sus pruebas, pero deben tener instaladas sus dependencias.

El benchmark no define un SLA ni evalúa concurrencia productiva: compara
ejecuciones locales sobre los mismos fixtures sintéticos. La cobertura identifica
líneas ejecutadas durante las pruebas; no equivale por sí sola a corrección
funcional.

## Matriz requisito → prueba

El panel **Matriz requisito → prueba** enlaza las 67 reglas de negocio (RB-001…RB-067)
de la [especificación funcional](../LogAnalyzerAI_Copilot_Starter/docs/01-funcional/LogAnalyzer_AI_Especificacion_Funcional_v1_0.md)
con pruebas automatizadas reales del backend:

- El mapeo vive en [traceability.json](traceability.json). Títulos y apartados se leen de la
  especificación, así que no se duplican. Las RB sin oráculo automatizable figuran como
  **Manual**, con su justificación (actualmente RB-036 y RB-061).
- **Trazabilidad RB** ejecuta solo las pruebas enlazadas (unas 230 funciones, unos 640 casos y
  2 minutos aproximadamente). Les pasa la selección a pytest mediante un archivo `@` y guarda el
  resultado JUnit en `reports/junit.xml`. Las comprobaciones de backend, cobertura y suite
  completa también actualizan ese informe.
- Cada requisito aparece como **Verificado**, **Fallido**, **Sin ejecutar**, **Manual**,
  **Traza rota** (la prueba citada ya no existe) o **Sin pruebas**. Al pulsar una celda se ven
  sus pruebas y casos parametrizados; **Exportar CSV** descarga la matriz como evidencia.
- Cada requisito automatizado puede ejecutarse de forma independiente desde su detalle
  con **Ejecutar RB-XXX**. La consola guarda un informe JUnit separado para ese requisito
  y actualiza únicamente su resultado, sin borrar la evidencia de los demás. Los requisitos
  manuales o sin pruebas ejecutables muestran una explicación en lugar del botón activo.
- `npm test` comprueba que el mapeo real cubre las 67 RB y que no cita pruebas inexistentes:
  renombrar o borrar una prueba enlazada hace fallar la consola.

Para enlazar una prueba nueva, añade `tests/ruta/test_archivo.py::test_nombre` a la RB
correspondiente en `traceability.json` y ejecuta `npm test`.

## Pruebas de la consola

```powershell
npm test
npm run check
```
