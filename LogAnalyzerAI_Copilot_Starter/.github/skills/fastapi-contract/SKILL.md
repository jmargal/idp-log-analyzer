---
name: fastapi-contract
description: Crear y verificar rutas FastAPI, DTOs Pydantic v2, multipart, errores HTTP homogéneos, filtros, paginación y OpenAPI de los siete endpoints del MVP. Usar en M3/M4 y revisiones de contrato.
---
# Skill: implementación HTTP contract-first

1. Lee anexo Parte II, secciones 8–16, antes de tocar router/DTO. Reutiliza servicio y repositorio, no metas lógica de parser en ruta.
2. Prepara tabla método/ruta/entrada/respuesta/códigos para los 7 endpoints **sin añadir octavo por iniciativa**.
3. `POST /analyses`: multipart con nombres precisos, validar extensiones/bytes/UTF-8/format, procesar de manera síncrona y responder `201`/`Location`, sin IA.
4. Listar/detallar/issues/report: DTOs públicos, `null` explícito donde contrato lo indica, paginación y orden estables, report sin diagnóstico si no existe.
5. `POST /diagnose`: `force` query, caché/lock/error IA mapeado. No invocar al abrir report.
6. DELETE: 204 sin cuerpo, cascada y 404 si no existe.
7. Transformar errores FastAPI/Pydantic en envoltura contractual con `request_id`, `details` seguros. Cuidar 422 UUID inválidos y 415/413 upload.
8. Tests de OpenAPI, valores límites y codificación de errores. TestClient offline, DB tmp.

## Resultado

Contrato implementado, pruebas HTTP pass, ejemplos curl actualizados con fixtures sintéticas y documentación Swagger concordante.
