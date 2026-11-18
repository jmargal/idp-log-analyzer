# Ejemplos ejecutables

Logs sinteticos para probar los parsers actuales, sin servidor, base de datos ni IA.
Esta demo no agrupa incidencias ni genera todavia el informe completo.

## Ejecutar en PowerShell

Desde la carpeta del proyecto, con su entorno virtual ya instalado:

```powershell
cd C:\idp\LogAnalyzerAI_Copilot_Starter
.\.venv\Scripts\python.exe .\examples\parse_logs.py
```

Sin argumentos se procesa [spring_boot.log](spring_boot.log).
Para elegir otro ejemplo:

```powershell
.\.venv\Scripts\python.exe .\examples\parse_logs.py .\examples\python_logging.log
.\.venv\Scripts\python.exe .\examples\parse_logs.py .\examples\nginx_access.log
.\.venv\Scripts\python.exe .\examples\parse_logs.py .\examples\json_lines.jsonl
.\.venv\Scripts\python.exe .\examples\parse_logs.py .\examples\json_lines_partial.jsonl
```

El script muestra JSON con formato detectado, lineas fisicas, eventos reconocidos,
lineas no interpretadas y los eventos normalizados. `line_start` y `line_end`
indican las lineas que forman cada evento; una traza no crea eventos adicionales.
Las fechas sin zona (ejemplo Python) se conservan sin asignarles UTC.

## Resultados esperados

| Archivo | Formato | Lineas | Eventos | No interpretadas |
| --- | --- | --- | --- | --- |
| [spring_boot.log](spring_boot.log) | SPRING_BOOT | 6 | 4 | 0 |
| [python_logging.log](python_logging.log) | PYTHON_LOGGING | 7 | 3 | 0 |
| [nginx_access.log](nginx_access.log) | NGINX_ACCESS | 5 | 5 | 0 |
| [json_lines.jsonl](json_lines.jsonl) | JSON_LINES | 4 | 4 | 0 |
| [json_lines_partial.jsonl](json_lines_partial.jsonl) | JSON_LINES | 3 | 2 | 1 |

En Spring se reconoce `java.sql.SQLTimeoutException` en el evento de las lineas 3-5.
En Python se reconoce `ValueError` en el evento de las lineas 2-6.
En Nginx, 200/301 son INFO, 404 es WARN y 500/503 son ERROR.
El JSONL parcial contiene una linea mal formada intencionalmente: no bloquea los otros eventos.

## Probar un formato explicito

```powershell
.\.venv\Scripts\python.exe .\examples\parse_logs.py .\examples\nginx_access.log --format NGINX_ACCESS
```

Para comprobar un rechazo, pide un formato incorrecto:

```powershell
.\.venv\Scripts\python.exe .\examples\parse_logs.py .\examples\nginx_access.log --format JSON_LINES
```

Se devuelve `FORMAT_MISMATCH` y un codigo de salida 1, sin cambiar de parser automaticamente.
`--help` muestra las opciones disponibles.

## Preparacion y limites

Si aun no existe el entorno, consulta la [instalacion del proyecto](../README.md).
El script usa los parsers instalados del proyecto, limita la lectura a 2 MiB y exige UTF-8/BOM.
No sustituye a la futura validacion de subidas HTTP.

**Usa solo datos sinteticos:** los mensajes se muestran sin sanear. El saneador no esta
implementado; no introduzcas credenciales, logs privados ni informacion personal.
Nada se guarda en SQLite ni se envia a servicios externos.
