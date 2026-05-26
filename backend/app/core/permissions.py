from fastapi import Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.db import get_db
from app.models.project_member import ProjectMember
from app.models.user import User


class ProjectRole:
    OWNER = "owner"
    EDITOR = "editor"
    VIEWER = "viewer"


async def get_project_member(
    project_id: int,
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> ProjectMember:
    """校验用户在该项目中的成员身份，返回 ProjectMember 记录"""
    result = await db.execute(
        select(ProjectMember).where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == current_user.id,
        )
    )
    member = result.scalar_one_or_none()
    if member is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this project",
        )
    return member


async def require_editor(
    project_id: int,
    member: ProjectMember = Depends(get_project_member),  # noqa: B008
) -> ProjectMember:
    if member.role not in (ProjectRole.OWNER, ProjectRole.EDITOR):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Editor or Owner role required",
        )
    return member


async def require_owner(
    project_id: int,
    member: ProjectMember = Depends(get_project_member),  # noqa: B008
) -> ProjectMember:
    if member.role != ProjectRole.OWNER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Owner role required",
        )
    return member


async def require_admin(
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> User:
    """Validate the current user has platform-level admin role."""
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin role required",
        )
    return current_user
