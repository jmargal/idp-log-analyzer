# LogAnalyzer AI · Consola de calidad

Frontal local para ejecutar únicamente comprobaciones predefinidas del backend y del frontal:

- pruebas del backend;
- cobertura Python con `pytest-cov`;
- Ruff y mypy;
- pruebas y comprobación sintáctica del frontal;
- medición local de rendimiento con logs sintéticos.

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

El benchmark no define un SLA ni evalúa concurrencia productiva: compara ejecuciones locales sobre los mismos fixtures sintéticos. La cobertura identifica líneas ejecutadas durante las pruebas; no equivale por sí sola a corrección funcional.

## Pruebas de la consola

```powershell
npm test
npm run check
```
