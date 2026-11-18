"""Contrato del catálogo de errores frente a la tabla §17 del anexo técnico."""

from app.core.errors import ERROR_CATALOG, AppError, ErrorCode

# Oráculo base del anexo §17, ampliado por los ADR indicados.
EXPECTED_HTTP_STATUS = {
    "AUTH_DISABLED": 503,
    "AUTH_REQUIRED": 401,
    "INVALID_CREDENTIALS": 401,
    "CSRF_REJECTED": 403,
    "RATE_LIMITED": 429,
    "ACCOUNT_UNAVAILABLE": 409,
    "RESOURCE_NOT_FOUND": 404,
    "RESOURCE_CONFLICT": 409,
    "REQUEST_TOO_LARGE": 413,
    "MISSING_LOG_FILE": 422,
    "INVALID_FIELD": 422,
    "INVALID_ANALYSIS_ID": 422,
    "INVALID_PAGINATION": 422,
    "INVALID_DATE_RANGE": 422,
    "LOG_FILE_TOO_LARGE": 413,
    "CONTEXT_FILE_TOO_LARGE": 413,
    "UNSUPPORTED_LOG_EXTENSION": 415,
    "UNSUPPORTED_CONTEXT_EXTENSION": 415,
    "INVALID_TEXT_ENCODING": 415,
    "EMPTY_FILE": 400,
    "AMBIGUOUS_LOG_FORMAT": 422,
    "UNSUPPORTED_LOG_FORMAT": 415,
    "FORMAT_MISMATCH": 422,
    "NO_VALID_EVENTS": 422,
    "ANALYSIS_NOT_FOUND": 404,
    "DIAGNOSIS_IN_PROGRESS": 409,
    # Añadido por FUP01 / ADR-041.
    "DIAGNOSIS_REQUIRED": 409,
    "AI_NOT_CONFIGURED": 503,
    "AI_PROVIDER_UNAVAILABLE": 503,
    "AI_INVALID_RESPONSE": 502,
    "AI_TIMEOUT": 504,
    "PERSISTENCE_ERROR": 500,
    "INTERNAL_ERROR": 500,
    # Añadidos por ADR-008.
    "ROUTE_NOT_FOUND": 404,
    "METHOD_NOT_ALLOWED": 405,
}


def test_catalog_matches_contract_table() -> None:
    actual = {code.value: status for code, (status, _) in ERROR_CATALOG.items()}

    assert actual == EXPECTED_HTTP_STATUS
    assert set(ErrorCode) == set(ERROR_CATALOG)


def test_app_error_defaults_to_catalog_message() -> None:
    error = AppError(ErrorCode.EMPTY_FILE)

    assert error.status_code == 400
    assert error.message == ERROR_CATALOG[ErrorCode.EMPTY_FILE][1]
    assert error.details == {}
