"""Standardized application exceptions and error response helpers."""
from __future__ import annotations

from typing import Any, Dict, Optional


class AppException(Exception):
    """Base application exception with standardized API error payload."""

    def __init__(
        self,
        message: str,
        status_code: int = 400,
        code: str = "BAD_REQUEST",
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code
        self.details = details or {}


class UnauthorizedError(AppException):
    def __init__(self, message: str = "Authentication required.") -> None:
        super().__init__(message=message, status_code=401, code="UNAUTHORIZED")


class ForbiddenError(AppException):
    def __init__(self, message: str = "You do not have permission to perform this action.") -> None:
        super().__init__(message=message, status_code=403, code="FORBIDDEN")


class NotFoundError(AppException):
    def __init__(self, message: str = "Requested resource was not found.") -> None:
        super().__init__(message=message, status_code=404, code="NOT_FOUND")


class ConflictError(AppException):
    def __init__(self, message: str = "Resource already exists.") -> None:
        super().__init__(message=message, status_code=409, code="CONFLICT")


class ValidationAppError(AppException):
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None) -> None:
        super().__init__(
            message=message, status_code=422, code="VALIDATION_ERROR", details=details
        )


class RateLimitExceededError(AppException):
    def __init__(self, message: str = "Too many requests. Please slow down.") -> None:
        super().__init__(message=message, status_code=429, code="RATE_LIMIT_EXCEEDED")


class ExternalServiceError(AppException):
    def __init__(self, message: str = "Upstream service unavailable.") -> None:
        super().__init__(message=message, status_code=503, code="SERVICE_UNAVAILABLE")


def format_error_payload(code: str, message: str, details: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    return {
        "success": False,
        "error": {
            "code": code,
            "message": message,
            "details": details or {},
        },
    }
