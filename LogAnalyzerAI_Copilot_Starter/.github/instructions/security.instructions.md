---
name: Sensitive input handling
description: Límites de archivos, sanitización de secretos y prevención de prompt injection al tratar entradas no confiables.
applyTo: "app/security/**/*.py"
---
# Seguridad de entradas

- Consultar `docs/06-seguridad/SECURITY_AI.md` y RB-001..005, RB-037..044.
- Límite real por bytes antes de parsear: logs 2 MiB, Markdown 20 KiB. UTF-8/BOM válido; rechazar binario e inputs sin eventos.
- No descargar URLs incluidas en logs o Markdown, no ejecutar contenido, no usar nombre original como ruta sin normalización segura.
- Detectar y ocultar emails, IP, claves/tokens, auth headers, credenciales en URL, campos sensibles en query params; tests sintéticos adversos.
- Depurar antes de SQLite o proveedor IA; no prometer anonimización perfecta.
- Excepciones de sanitizador no deben causar persistencia parcial ni mensajes con contenido sensible.
