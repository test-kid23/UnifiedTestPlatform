"""FastAPI exception handlers — converts domain exceptions to HTTP responses."""

from __future__ import annotations

from fastapi import Request
from fastapi.responses import JSONResponse

from app.core.exceptions import AuthError, ConflictError, DomainError, ForbiddenError, NotFoundError
from app.i18n import detect_locale, get_message
from app.schemas.common import APIResponse


def _get_message(exc: DomainError, request: Request) -> str:
    """Get the translated message for a domain exception."""
    locale = detect_locale(request.headers.get("accept-language"))
    if exc.message_key:
        translated = get_message(exc.message_key, locale)
        if translated != exc.message_key:
            return translated
    return exc.message or get_message(exc.code.lower(), locale)


async def domain_error_handler(request: Request, exc: DomainError) -> JSONResponse:
    status_map = {
        "NOT_FOUND": 404,
        "CONFLICT": 409,
        "AUTH_ERROR": 401,
        "FORBIDDEN": 403,
    }
    status_code = status_map.get(exc.code, 400)
    return JSONResponse(
        status_code=status_code,
        content=APIResponse.error(
            code=status_code, message=_get_message(exc, request)
        ).model_dump(),
    )


async def not_found_handler(request: Request, exc: NotFoundError) -> JSONResponse:
    return JSONResponse(
        status_code=404,
        content=APIResponse.error(
            code=404, message=_get_message(exc, request)
        ).model_dump(),
    )


async def conflict_handler(request: Request, exc: ConflictError) -> JSONResponse:
    return JSONResponse(
        status_code=409,
        content=APIResponse.error(
            code=409, message=_get_message(exc, request)
        ).model_dump(),
    )


async def auth_error_handler(request: Request, exc: AuthError) -> JSONResponse:
    return JSONResponse(
        status_code=401,
        content=APIResponse.error(
            code=401, message=_get_message(exc, request)
        ).model_dump(),
    )


async def forbidden_handler(request: Request, exc: ForbiddenError) -> JSONResponse:
    return JSONResponse(
        status_code=403,
        content=APIResponse.error(
            code=403, message=_get_message(exc, request)
        ).model_dump(),
    )
