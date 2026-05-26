from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.permissions import require_admin
from app.models.user import User
from app.schemas.admin import AdminResetPassword, AdminUserResponse, AdminUserUpdate
from app.schemas.common import APIResponse
from app.services.admin_service import AdminService

router = APIRouter(prefix="/api/v1/admin", tags=["admin"])


@router.get("/users")
async def list_users(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    username: str | None = None,
    email: str | None = None,
    role: str | None = Query(None, pattern=r"^(admin|user)$"),
    is_active: bool | None = None,
    db: AsyncSession = Depends(get_db),  # noqa: B008
    _admin: User = Depends(require_admin),  # noqa: B008
) -> dict:
    service = AdminService(db)
    users, total = await service.list_users(
        page=page, size=size,
        username=username, email=email,
        role=role, is_active=is_active,
    )
    items = [
        AdminUserResponse(
            id=u.id,
            username=u.username,
            email=u.email,
            role=u.role,
            is_active=u.is_active,
            created_at=u.created_at.isoformat(),
            updated_at=u.updated_at.isoformat(),
        )
        for u in users
    ]
    return APIResponse.ok(
        data={
            "items": [i.model_dump() for i in items],
            "total": total,
            "page": page,
            "size": size,
            "has_more": (page * size) < total,
        }
    ).model_dump()


@router.get("/users/{user_id}")
async def get_user(
    user_id: int,
    db: AsyncSession = Depends(get_db),  # noqa: B008
    _admin: User = Depends(require_admin),  # noqa: B008
) -> dict:
    service = AdminService(db)
    user = await service.get_user_detail(user_id)
    if user is None:
        return APIResponse.error(404, "User not found").model_dump()
    projects = await service.get_user_projects(user_id)
    resp = AdminUserResponse(
        id=user.id,
        username=user.username,
        email=user.email,
        role=user.role,
        is_active=user.is_active,
        created_at=user.created_at.isoformat(),
        updated_at=user.updated_at.isoformat(),
        projects=projects,
    )
    return APIResponse.ok(data=resp.model_dump()).model_dump()


@router.put("/users/{user_id}")
async def update_user(
    user_id: int,
    body: AdminUserUpdate,
    db: AsyncSession = Depends(get_db),  # noqa: B008
    admin: User = Depends(require_admin),  # noqa: B008
) -> dict:
    service = AdminService(db)
    user = await service.update_user(
        user_id, role=body.role, is_active=body.is_active,
    )
    if user is None:
        return APIResponse.error(404, "User not found").model_dump()
    return APIResponse.ok(
        data=AdminUserResponse(
            id=user.id,
            username=user.username,
            email=user.email,
            role=user.role,
            is_active=user.is_active,
            created_at=user.created_at.isoformat(),
            updated_at=user.updated_at.isoformat(),
        ).model_dump()
    ).model_dump()


@router.post("/users/{user_id}/reset-password")
async def reset_password(
    user_id: int,
    body: AdminResetPassword | None = None,
    db: AsyncSession = Depends(get_db),  # noqa: B008
    _admin: User = Depends(require_admin),  # noqa: B008
) -> dict:
    service = AdminService(db)
    new_pw = body.new_password if body else None
    user, password = await service.reset_password(user_id, new_pw)
    if user is None:
        return APIResponse.error(404, "User not found").model_dump()
    return APIResponse.ok(data={"new_password": password}).model_dump()
