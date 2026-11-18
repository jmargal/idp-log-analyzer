---
name: Deterministic log parsers
description: Reglas para detectores y parsers de Spring Boot, Python, Nginx y JSON Lines con multilinea y eventos normalizados.
applyTo: "app/parsers/**/*.py"
---
# Parsers

- Leer `docs/03-arquitectura/CONTRACT_FREEZE.md` para C1/C2 antes de modificar un parser. El contrato del evento/resultado lo controla el integrador, no cada agente.
- Un parser **solo** identifica y normaliza: sin SQL, red, SDK IA o dependencias FastAPI.
- Respetar formato documentado. Detección AUTO basada en evidencia, rechazo por ambigüedad/insuficiencia; nunca fallback silencioso cuando usuario eligió perfil.
- Java/Python: líneas de stack/traceback pertenecen a un único evento; las líneas huérfanas/no interpretadas se contabilizan.
- Nginx combined: clasificar 1xx..3xx INFO, 4xx WARN, 5xx ERROR; no inferir que 404 implica bug. Nunca conservar query con token sensible.
- JSON Lines: una línea no vacía es un objeto JSON independiente; aliases documentados y línea inválida reportada, no abortar todo si existen otras válidas.
- Conservar números de línea y fechas sin inventar timezone; advertir al usuario cuando haya resultados parciales.
- Test unitario por perfil con ejemplos positivos, negativos y adversos; comprobar que no se crean eventos ficticios.
