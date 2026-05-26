from fastapi import APIRouter, Depends, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import COOKIE_MAX_AGE, TOKEN_COOKIE, get_current_user
from app.core.db import get_db
from app.models.user import User
from app.schemas.auth import (
    TokenResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)
from app.schemas.common import APIResponse
from app.services.auth_service import AuthService

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


def _set_token_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=TOKEN_COOKIE,
        value=token,
        max_age=COOKIE_MAX_AGE,
        httponly=True,
        samesite="lax",
        secure=False,  # set True in production behind HTTPS
        path="/",
    )


@router.post("/register", response_model=APIResponse[TokenResponse])
async def register(
    req: UserRegisterRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[TokenResponse]:
    service = AuthService(db)
    result = await service.register(req)
    _set_token_cookie(response, result.access_token)
    return APIResponse.ok(data=result)


@router.post("/login", response_model=APIResponse[TokenResponse])
async def login(
    req: UserLoginRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[TokenResponse]:
    service = AuthService(db)
    result = await service.login(req.username, req.password)
    _set_token_cookie(response, result.access_token)
    return APIResponse.ok(data=result)


@router.post("/logout")
async def logout(response: Response) -> APIResponse[None]:
    response.delete_cookie(key=TOKEN_COOKIE, path="/")
    return APIResponse.ok(message="Logged out")


@router.get("/me", response_model=APIResponse[UserResponse])
async def get_me(
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> APIResponse[UserResponse]:
    return APIResponse.ok(data=UserResponse.model_validate(current_user))
