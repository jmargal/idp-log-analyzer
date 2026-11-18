---
name: FastAPI HTTP contract
description: Aplicar contrato REST v1 y validaciones de FastAPI/DTOs al implementar rutas y schemas públicos.
applyTo: "app/api/**/*.py"
---
# API HTTP

- Leer secciones 8 a 16 del anexo técnico; solo siete endpoints de negocio. Prohibido renombrar parámetros, cambiar semántica o añadir rutas por conveniencia.
- Rutas finas: validar entradas/DI, invocar caso de uso, serializar DTO, devolver código HTTP. Sin regex de logs, prompts ni consultas SQL directas.
- `POST /analyses` acepta `multipart/form-data` con nombres exactos y devuelve `201` con `Location`; nunca invoca IA.
- `POST /diagnose` usa query `force` booleano, caché/estado/409; no promete ejecución asíncrona.
- UUID mal formados/errores de negocio/validación Pydantic deben mapearse a envoltura homogénea `error.code`,`error.message`,`error.details`,`error.request_id`.
- Paginación estable: `page>=1`, `1<=page_size<=100`, orden enumerado y desempate por id. Página vacía > final devuelve `200`.
- `DELETE` físico 204 sin cuerpo y cascade. El reporte no debe inventar diagnóstico si `NOT_REQUESTED`.
- Probar OpenAPI y rutas con TestClient/HTTPX sin proveedor real ni DB de usuario.
