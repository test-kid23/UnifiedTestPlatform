from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.db import get_db
from app.core.permissions import get_project_member, require_editor, require_owner
from app.models.project_member import ProjectMember
from app.models.user import User
from app.schemas.common import APIResponse
from app.schemas.project import (
    MemberAdd,
    MemberResponse,
    ProjectCreate,
    ProjectResponse,
    ProjectUpdate,
)
from app.services.project_service import ProjectService

projects_router = APIRouter(prefix="/api/v1/projects", tags=["projects"])


@projects_router.get("", response_model=APIResponse[list[ProjectResponse]])
async def list_projects(
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[list[ProjectResponse]]:
    service = ProjectService(db)
    projects = await service.list_user_projects(current_user.id)
    return APIResponse.ok(
        data=[ProjectResponse.model_validate(p) for p in projects]
    )


@projects_router.post("", response_model=APIResponse[ProjectResponse], status_code=201)
async def create_project(
    req: ProjectCreate,
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[ProjectResponse]:
    service = ProjectService(db)
    project = await service.create(current_user, req)
    return APIResponse.ok(data=ProjectResponse.model_validate(project))


project_router = APIRouter(prefix="/api/v1/projects/{project_id}", tags=["projects"])


@project_router.get("", response_model=APIResponse[ProjectResponse])
async def get_project(
    project_id: int,
    member: ProjectMember = Depends(get_project_member),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[ProjectResponse]:
    service = ProjectService(db)
    project = await service.get(project_id)
    return APIResponse.ok(data=ProjectResponse.model_validate(project))


@project_router.put("", response_model=APIResponse[ProjectResponse])
async def update_project(
    project_id: int,
    req: ProjectUpdate,
    member: ProjectMember = Depends(require_editor),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[ProjectResponse]:
    service = ProjectService(db)
    project = await service.update(project_id, req)
    return APIResponse.ok(data=ProjectResponse.model_validate(project))


@project_router.delete("", response_model=APIResponse[None])
async def delete_project(
    project_id: int,
    member: ProjectMember = Depends(require_owner),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[None]:
    service = ProjectService(db)
    await service.delete(project_id)
    return APIResponse.ok(message="Project deleted")


@project_router.get("/members", response_model=APIResponse[list[MemberResponse]])
async def list_members(
    project_id: int,
    member: ProjectMember = Depends(get_project_member),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[list[MemberResponse]]:
    service = ProjectService(db)
    members = await service.list_members(project_id)
    return APIResponse.ok(
        data=[MemberResponse.model_validate(m) for m in members]
    )


@project_router.post(
    "/members", response_model=APIResponse[MemberResponse], status_code=201
)
async def add_member(
    project_id: int,
    req: MemberAdd,
    member: ProjectMember = Depends(require_owner),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[MemberResponse]:
    service = ProjectService(db)
    new_member = await service.add_member(project_id, req)
    return APIResponse.ok(data=MemberResponse.model_validate(new_member))


@project_router.delete("/members/{user_id}", response_model=APIResponse[None])
async def remove_member(
    project_id: int,
    user_id: int,
    member: ProjectMember = Depends(require_owner),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[None]:
    service = ProjectService(db)
    await service.remove_member(project_id, user_id)
    return APIResponse.ok(message="Member removed")
