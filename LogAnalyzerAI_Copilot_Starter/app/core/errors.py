"""Catálogo centralizado de errores de negocio (anexo técnico §17)."""

from enum import StrEnum
from typing import Any


class ErrorCode(StrEnum):
    AUTH_DISABLED = "AUTH_DISABLED"
    AUTH_REQUIRED = "AUTH_REQUIRED"
    INVALID_CREDENTIALS = "INVALID_CREDENTIALS"
    CSRF_REJECTED = "CSRF_REJECTED"
    RATE_LIMITED = "RATE_LIMITED"
    ACCOUNT_UNAVAILABLE = "ACCOUNT_UNAVAILABLE"
    RESOURCE_NOT_FOUND = "RESOURCE_NOT_FOUND"
    RESOURCE_CONFLICT = "RESOURCE_CONFLICT"
    REQUEST_TOO_LARGE = "REQUEST_TOO_LARGE"
    MISSING_LOG_FILE = "MISSING_LOG_FILE"
    INVALID_FIELD = "INVALID_FIELD"
    INVALID_ANALYSIS_ID = "INVALID_ANALYSIS_ID"
    INVALID_PAGINATION = "INVALID_PAGINATION"
    INVALID_DATE_RANGE = "INVALID_DATE_RANGE"
    LOG_FILE_TOO_LARGE = "LOG_FILE_TOO_LARGE"
    CONTEXT_FILE_TOO_LARGE = "CONTEXT_FILE_TOO_LARGE"
    UNSUPPORTED_LOG_EXTENSION = "UNSUPPORTED_LOG_EXTENSION"
    UNSUPPORTED_CONTEXT_EXTENSION = "UNSUPPORTED_CONTEXT_EXTENSION"
    INVALID_TEXT_ENCODING = "INVALID_TEXT_ENCODING"
    EMPTY_FILE = "EMPTY_FILE"
    AMBIGUOUS_LOG_FORMAT = "AMBIGUOUS_LOG_FORMAT"
    UNSUPPORTED_LOG_FORMAT = "UNSUPPORTED_LOG_FORMAT"
    FORMAT_MISMATCH = "FORMAT_MISMATCH"
    NO_VALID_EVENTS = "NO_VALID_EVENTS"
    ANALYSIS_NOT_FOUND = "ANALYSIS_NOT_FOUND"
    DIAGNOSIS_IN_PROGRESS = "DIAGNOSIS_IN_PROGRESS"
    DIAGNOSIS_REQUIRED = "DIAGNOSIS_REQUIRED"
    AI_NOT_CONFIGURED = "AI_NOT_CONFIGURED"
    AI_PROVIDER_UNAVAILABLE = "AI_PROVIDER_UNAVAILABLE"
    AI_INVALID_RESPONSE = "AI_INVALID_RESPONSE"
    AI_TIMEOUT = "AI_TIMEOUT"
    PERSISTENCE_ERROR = "PERSISTENCE_ERROR"
    INTERNAL_ERROR = "INTERNAL_ERROR"
    ROUTE_NOT_FOUND = "ROUTE_NOT_FOUND"
    METHOD_NOT_ALLOWED = "METHOD_NOT_ALLOWED"


# Código -> (estado HTTP, mensaje recomendado en español).
ERROR_CATALOG: dict[ErrorCode, tuple[int, str]] = {
    ErrorCode.AUTH_DISABLED: (503, "El acceso con cuentas no esta activado."),
    ErrorCode.AUTH_REQUIRED: (401, "Debes iniciar sesion para continuar."),
    ErrorCode.INVALID_CREDENTIALS: (401, "Usuario o contraseña incorrectos."),
    ErrorCode.CSRF_REJECTED: (
        403,
        "No se pudo verificar el origen o la proteccion de la solicitud.",
    ),
    ErrorCode.RATE_LIMITED: (429, "Demasiados intentos. Espera un minuto antes de repetir."),
    ErrorCode.ACCOUNT_UNAVAILABLE: (409, "No se puede registrar una cuenta con esos datos."),
    ErrorCode.RESOURCE_NOT_FOUND: (404, "El recurso solicitado no esta disponible."),
    ErrorCode.RESOURCE_CONFLICT: (409, "Ya existe un recurso con ese nombre."),
    ErrorCode.REQUEST_TOO_LARGE: (413, "El cuerpo de la solicitud supera el limite permitido."),
    ErrorCode.MISSING_LOG_FILE: (422, "Falta el archivo de logs obligatorio."),
    ErrorCode.INVALID_FIELD: (422, "Uno o varios parámetros son inválidos."),
    ErrorCode.INVALID_ANALYSIS_ID: (422, "El identificador no es un UUID válido."),
    ErrorCode.INVALID_PAGINATION: (422, "Página o tamaño fuera de los límites."),
    ErrorCode.INVALID_DATE_RANGE: (422, "El rango de fechas es inconsistente."),
    ErrorCode.LOG_FILE_TOO_LARGE: (413, "El log supera el límite permitido."),
    ErrorCode.CONTEXT_FILE_TOO_LARGE: (413, "El Markdown supera el límite permitido."),
    ErrorCode.UNSUPPORTED_LOG_EXTENSION: (415, "Extensión de archivo de logs no admitida."),
    ErrorCode.UNSUPPORTED_CONTEXT_EXTENSION: (415, "El contexto debe ser .md."),
    ErrorCode.INVALID_TEXT_ENCODING: (415, "El archivo no está codificado en UTF-8."),
    ErrorCode.EMPTY_FILE: (400, "El archivo está vacío o no contiene datos útiles."),
    ErrorCode.AMBIGUOUS_LOG_FORMAT: (422, "No es posible elegir un parser inequívocamente."),
    ErrorCode.UNSUPPORTED_LOG_FORMAT: (415, "No coincide con los perfiles admitidos."),
    ErrorCode.FORMAT_MISMATCH: (422, "El formato declarado no coincide con el contenido."),
    ErrorCode.NO_VALID_EVENTS: (422, "No se ha reconocido ningún evento válido."),
    ErrorCode.ANALYSIS_NOT_FOUND: (404, "No existe análisis con ese identificador."),
    ErrorCode.DIAGNOSIS_IN_PROGRESS: (409, "Hay un diagnóstico activo para el análisis."),
    ErrorCode.DIAGNOSIS_REQUIRED: (409, "Completa el diagnóstico IA antes de hacer preguntas."),
    ErrorCode.AI_NOT_CONFIGURED: (503, "El proveedor de IA no está configurado."),
    ErrorCode.AI_PROVIDER_UNAVAILABLE: (503, "El proveedor de IA no está disponible."),
    ErrorCode.AI_INVALID_RESPONSE: (502, "El proveedor devolvió información no válida."),
    ErrorCode.AI_TIMEOUT: (504, "El proveedor no respondió dentro del plazo."),
    ErrorCode.PERSISTENCE_ERROR: (500, "No fue posible completar la operación."),
    ErrorCode.INTERNAL_ERROR: (500, "Se produjo un error interno no esperado."),
    ErrorCode.ROUTE_NOT_FOUND: (404, "La ruta solicitada no existe."),
    ErrorCode.METHOD_NOT_ALLOWED: (405, "Método HTTP no admitido en esta ruta."),
}


class AppError(Exception):
    """Error de negocio con código estable; se serializa con la envoltura homogénea."""

    def __init__(
        self,
        code: ErrorCode,
        message: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        status_code, default_message = ERROR_CATALOG[code]
        super().__init__(code.value)
        self.code = code
        self.status_code = status_code
        self.message = message or default_message
        self.details: dict[str, Any] = details or {}
