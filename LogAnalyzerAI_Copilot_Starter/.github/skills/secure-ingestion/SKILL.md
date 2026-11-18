---
name: secure-ingestion
description: Validar subida de logs y Markdown opcional, UTF-8/BOM, tamaño máximo y sanitización de datos sensibles antes de persistencia o consulta al modelo. Usar al programar ingestión y revisar privacidad/SSRF/prompt injection.
---
# Skill: archivos no confiables y sanitización

1. Revisa `docs/06-seguridad/SECURITY_AI.md` y RB-001..007/RB-037..044.
2. Restringe por bytes leídos (2 MiB logs, 20 KiB MD), no por Content-Length solamente; test justo en límite y +1 byte.
3. Rechaza archivos vacíos/no UTF-8/binarios o con contenido no compatible; admite BOM UTF-8.
4. Acepta solo extensión permitida como primer filtro, pero detecta formato leyendo su contenido, sin confiar en MIME.
5. No ejecutar código del archivo, no descomprimir, no seguir enlaces, no usar nombres originales como ruta, no hacer descargas/SSRF.
6. Normaliza nombres base, sanitiza emails, IPs, auth, tokens, passwords, sensitive query y fragmentos; usa etiquetas `[REDACTED_*]`.
7. Protege persistencia y prompts antes de guardar o enviar; no registrar raw/tracebacks secretos durante fallos.
8. Tests de secretos sintéticos y delimitación de instrucciones maliciosas. Explica limitaciones conocidas de la redacción; no afirmes cumplimiento de privacidad perfecto.

## Resultado

Componente de validación/sanidad de entrada aislado, tests de bordes, y ninguna fuga conocida en muestras, Markdown o peticiones al proveedor.
