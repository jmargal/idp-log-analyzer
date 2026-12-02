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

## Pruebas de la consola

```powershell
npm test
npm run check
```
