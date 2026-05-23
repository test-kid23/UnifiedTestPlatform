from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.project import Project
from app.models.project_member import ProjectMember
from app.models.user import User
from app.schemas.project import MemberAdd, ProjectCreate, ProjectUpdate


class ProjectService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def list_user_projects(self, user_id: int) -> list[Project]:
        result = await self.db.execute(
            select(Project)
            .join(ProjectMember, ProjectMember.project_id == Project.id)
            .where(ProjectMember.user_id == user_id)
            .order_by(Project.created_at.desc())
        )
        return list(result.scalars().all())

    async def create(self, user: User, data: ProjectCreate) -> Project:
        project = Project(
            name=data.name,
            description=data.description,
            owner_id=user.id,
        )
        self.db.add(project)
        await self.db.flush()

        # Auto-add creator as owner member
        member = ProjectMember(
            project_id=project.id,
            user_id=user.id,
            role="owner",
        )
        self.db.add(member)
        await self.db.flush()
        await self.db.refresh(project)
        return project

    async def get(self, project_id: int) -> Project:
        result = await self.db.execute(
            select(Project).where(Project.id == project_id)
        )
        project = result.scalar_one_or_none()
        if project is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found",
            )
        return project

    async def update(self, project_id: int, data: ProjectUpdate) -> Project:
        project = await self.get(project_id)
        if data.name is not None:
            project.name = data.name
        if data.description is not None:
            project.description = data.description
        await self.db.flush()
        await self.db.refresh(project)
        return project

    async def delete(self, project_id: int) -> None:
        project = await self.get(project_id)
        await self.db.delete(project)
        await self.db.flush()

    async def add_member(self, project_id: int, data: MemberAdd) -> ProjectMember:
        # Check project exists
        await self.get(project_id)

        # Check user exists
        user_result = await self.db.execute(
            select(User).where(User.id == data.user_id)
        )
        if user_result.scalar_one_or_none() is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        # Check if already a member
        existing = await self.db.execute(
            select(ProjectMember).where(
                ProjectMember.project_id == project_id,
                ProjectMember.user_id == data.user_id,
            )
        )
        if existing.scalar_one_or_none() is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="User is already a member of this project",
            )

        member = ProjectMember(
            project_id=project_id,
            user_id=data.user_id,
            role=data.role,
        )
        self.db.add(member)
        await self.db.flush()
        await self.db.refresh(member)
        return member

    async def list_members(self, project_id: int) -> list[ProjectMember]:
        result = await self.db.execute(
            select(ProjectMember)
            .where(ProjectMember.project_id == project_id)
            .order_by(ProjectMember.joined_at.asc())
        )
        return list(result.scalars().all())

    async def remove_member(self, project_id: int, user_id: int) -> None:
        # Prevent removing the owner
        owner_check = await self.db.execute(
            select(ProjectMember).where(
                ProjectMember.project_id == project_id,
                ProjectMember.user_id == user_id,
                ProjectMember.role == "owner",
            )
        )
        if owner_check.scalar_one_or_none() is not None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot remove the project owner",
            )

        target = await self.db.execute(
            select(ProjectMember).where(
                ProjectMember.project_id == project_id,
                ProjectMember.user_id == user_id,
            )
        )
        member = target.scalar_one_or_none()
        if member is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Member not found",
            )

        await self.db.delete(member)
        await self.db.flush()

    async def get_user_role(self, project_id: int, user_id: int) -> str | None:
        result = await self.db.execute(
            select(ProjectMember).where(
                ProjectMember.project_id == project_id,
                ProjectMember.user_id == user_id,
            )
        )
        member = result.scalar_one_or_none()
        return member.role if member else None
