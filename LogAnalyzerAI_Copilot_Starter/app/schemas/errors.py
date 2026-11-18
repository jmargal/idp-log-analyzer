"""Envoltura homogénea de errores HTTP (anexo técnico §8.3)."""

from typing import Any

from pydantic import BaseModel

from app.core.errors import ErrorCode


class ErrorBody(BaseModel):
    code: ErrorCode
    message: str
    details: dict[str, Any]
    request_id: str


class ErrorResponse(BaseModel):
    error: ErrorBody
