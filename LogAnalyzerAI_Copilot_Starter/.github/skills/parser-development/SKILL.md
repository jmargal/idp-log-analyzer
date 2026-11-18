---
name: parser-development
description: Implementar y probar un parser determinista de logs Spring Boot, Python logging, Nginx combined o JSON Lines, respetando un contrato de eventos normalizados y tratamiento multilínea. Usar en M1 o al depurar resultados de parsing.
---
# Skill: implementación de parser

## Precondiciones

C1 `NormalizedLogEvent` y C2 `ParserProtocol`/`ParseResult` congelados; ruta de archivo y tests asignada con propietario único. Revisa RB-008..023 y `TEST_DATA_MATRIX.md`.

## Procedimiento

1. Escribe un ejemplo positivo pequeño y otro adverso (traza multilínea, línea huérfana, fecha naive, HTTP 404/500 o JSON incorrecto según formato).
2. Fija la gramática reconocible y la evidencia de detección; ignora extensiones como prueba de sintaxis.
3. Recorre líneas manteniendo número de origen. Java/Python: inicio de encabezado abre evento y continuación se añade hasta el siguiente encabezado.
4. Extrae timestamp sin inventar zona, logger, nivel, mensaje, tipo de excepción, HTTP cuando corresponda.
5. Devuelve eventos puros y errores parciales; no asumas que cada línea es un evento.
6. Implementa nivel de prueba: nominal, multilinea, partial warnings, huérfanas, formato erróneo y límites.
7. Garantiza pureza: sin ORM, FastAPI, acceso a internet ni IA; la sanitización de persistencia pertenece a capa dedicada.
8. Entrega resultados de tests y limitaciones exactas del perfil (no afirmar compatibilidad genérica).

## Especificidades

- Spring Boot: perfiles concretos con encabezado validado, trazas de excepción de varias líneas.
- Python: `YYYY-MM-DD HH:MM:SS,mmm - logger - LEVEL - mensaje`, `Traceback (most recent call last)` multilinea.
- Nginx combined: extraer método, path, HTTP status y timestamp con offset; 4xx WARN, 5xx ERROR.
- JSON Lines: un JSON objeto por línea, aliases permitidos; líneas inválidas warning.

## Entrega

`Parser` funcionando, al menos 5 escenarios representativos de su formato, reporte de limitaciones y **sin cambios** a otros parsers ni a contratos congelados.
