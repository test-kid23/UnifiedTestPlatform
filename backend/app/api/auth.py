from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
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


@router.post("/register", response_model=APIResponse[TokenResponse])
async def register(
    req: UserRegisterRequest, db: AsyncSession = Depends(get_db)  # noqa: B008
) -> APIResponse[TokenResponse]:
    service = AuthService(db)
    result = await service.register(req)
    return APIResponse.ok(data=result)


@router.post("/login", response_model=APIResponse[TokenResponse])
async def login(
    req: UserLoginRequest, db: AsyncSession = Depends(get_db)  # noqa: B008
) -> APIResponse[TokenResponse]:
    service = AuthService(db)
    result = await service.login(req.username, req.password)
    return APIResponse.ok(data=result)


@router.get("/me", response_model=APIResponse[UserResponse])
async def get_me(
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> APIResponse[UserResponse]:
    return APIResponse.ok(data=UserResponse.model_validate(current_user))
