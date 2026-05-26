from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.db import get_db
from app.core.permissions import get_project_member, require_editor
from app.models.project_member import ProjectMember
from app.models.user import User
from app.schemas.common import APIResponse
from app.schemas.env_var import EnvVarCreate, EnvVarResponse, EnvVarUpdate
from app.services.env_var_service import EnvVarService

router = APIRouter(
    prefix="/api/v1/projects/{project_id}/env-vars", tags=["env-vars"]
)


@router.get("", response_model=APIResponse[list[EnvVarResponse]])
async def list_env_vars(
    project_id: int,
    member: ProjectMember = Depends(get_project_member),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[list[EnvVarResponse]]:
    svc = EnvVarService(db)
    vars_ = await svc.list(project_id)
    return APIResponse.ok(data=[EnvVarResponse.model_validate(v) for v in vars_])


@router.post("", response_model=APIResponse[EnvVarResponse], status_code=201)
async def create_env_var(
    project_id: int,
    req: EnvVarCreate,
    current_user: User = Depends(get_current_user),  # noqa: B008
    member: ProjectMember = Depends(require_editor),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[EnvVarResponse]:
    svc = EnvVarService(db)
    var = await svc.create(project_id, req)
    return APIResponse.ok(data=EnvVarResponse.model_validate(var))


@router.put("/{var_id}", response_model=APIResponse[EnvVarResponse])
async def update_env_var(
    project_id: int,
    var_id: int,
    req: EnvVarUpdate,
    current_user: User = Depends(get_current_user),  # noqa: B008
    member: ProjectMember = Depends(require_editor),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[EnvVarResponse]:
    svc = EnvVarService(db)
    var = await svc.update(var_id, req)
    return APIResponse.ok(data=EnvVarResponse.model_validate(var))


@router.delete("/{var_id}", response_model=APIResponse[None])
async def delete_env_var(
    project_id: int,
    var_id: int,
    current_user: User = Depends(get_current_user),  # noqa: B008
    member: ProjectMember = Depends(require_editor),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[None]:
    svc = EnvVarService(db)
    await svc.delete(var_id)
    return APIResponse.ok(message="Environment variable deleted")
