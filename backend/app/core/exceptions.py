"""Domain exceptions — raised by Service layer, converted to HTTP responses by the API layer.

This keeps Service modules framework-agnostic: they raise domain errors,
and the exception handlers in api/exception_handlers.py map them to HTTP status codes.
"""

from __future__ import annotations


class DomainError(Exception):
    """Base for all domain-level errors."""

    def __init__(
        self,
        message: str = "",
        code: str = "DOMAIN_ERROR",
        message_key: str | None = None,
    ) -> None:
        self.message = message
        self.code = code
        self.message_key = message_key
        super().__init__(message)


class NotFoundError(DomainError):
    """Requested resource does not exist."""

    def __init__(
        self,
        message: str = "",
        message_key: str = "not_found",
    ) -> None:
        super().__init__(message=message, code="NOT_FOUND", message_key=message_key)


class ConflictError(DomainError):
    """Resource already exists (duplicate)."""

    def __init__(
        self,
        message: str = "",
        message_key: str = "conflict",
    ) -> None:
        super().__init__(message=message, code="CONFLICT", message_key=message_key)


class AuthError(DomainError):
    """Authentication or authorization failure."""

    def __init__(
        self,
        message: str = "",
        message_key: str = "not_authenticated",
    ) -> None:
        super().__init__(message=message, code="AUTH_ERROR", message_key=message_key)


class ForbiddenError(DomainError):
    """User does not have permission."""

    def __init__(
        self,
        message: str = "",
        message_key: str = "forbidden",
    ) -> None:
        super().__init__(message=message, code="FORBIDDEN", message_key=message_key)
