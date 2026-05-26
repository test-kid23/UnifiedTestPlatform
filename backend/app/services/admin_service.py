"""Admin service — platform-level user management."""

from __future__ import annotations

import secrets
import string

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.models.project import Project
from app.models.project_member import ProjectMember
from app.models.user import User


def _generate_password(length: int = 12) -> str:
    alphabet = string.ascii_letters + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(length))


class AdminService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def list_users(
        self,
        page: int = 1,
        size: int = 20,
        username: str | None = None,
        email: str | None = None,
        role: str | None = None,
        is_active: bool | None = None,
    ) -> tuple[list[User], int]:
        query = select(User)
        count_q = select(func.count()).select_from(User)

        if username:
            query = query.where(User.username.contains(username))
            count_q = count_q.where(User.username.contains(username))
        if email:
            query = query.where(User.email.contains(email))
            count_q = count_q.where(User.email.contains(email))
        if role:
            query = query.where(User.role == role)
            count_q = count_q.where(User.role == role)
        if is_active is not None:
            query = query.where(User.is_active == is_active)
            count_q = count_q.where(User.is_active == is_active)

        result = await self.db.execute(count_q)
        total = result.scalar() or 0

        offset = (page - 1) * size
        query = query.order_by(User.created_at.desc()).offset(offset).limit(size)
        result = await self.db.execute(query)
        return list(result.scalars().all()), total

    async def get_user_detail(self, user_id: int) -> User | None:
        result = await self.db.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    async def get_user_projects(self, user_id: int) -> list[dict]:
        result = await self.db.execute(
            select(ProjectMember, Project.name)
            .join(Project, ProjectMember.project_id == Project.id)
            .where(ProjectMember.user_id == user_id)
        )
        return [
            {
                "project_id": pm.project_id,
                "project_name": pname,
                "role": pm.role,
            }
            for pm, pname in result.all()
        ]

    async def update_user(
        self, user_id: int, role: str | None = None, is_active: bool | None = None
    ) -> User | None:
        user = await self.get_user_detail(user_id)
        if user is None:
            return None
        if role is not None:
            user.role = role
        if is_active is not None:
            user.is_active = is_active
        await self.db.flush()
        return user

    async def reset_password(
        self, user_id: int, new_password: str | None = None
    ) -> tuple[User | None, str]:
        user = await self.get_user_detail(user_id)
        if user is None:
            return None, ""
        password = new_password or _generate_password()
        user.password_hash = hash_password(password)
        await self.db.flush()
        return user, password
