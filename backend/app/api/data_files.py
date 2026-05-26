from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.db import get_db
from app.core.permissions import get_project_member, require_editor
from app.models.project_member import ProjectMember
from app.models.user import User
from app.schemas.common import APIResponse
from app.schemas.data_file import DataFileCreate, DataFileResponse, DataFileUpdate
from app.services.data_file_service import DataFileService

router = APIRouter(
    prefix="/api/v1/projects/{project_id}/data-files", tags=["data-files"]
)


@router.get("", response_model=APIResponse[list[DataFileResponse]])
async def list_data_files(
    project_id: int,
    member: ProjectMember = Depends(get_project_member),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[list[DataFileResponse]]:
    svc = DataFileService(db)
    files = await svc.list(project_id)
    return APIResponse.ok(data=[DataFileResponse.model_validate(f) for f in files])


@router.post("", response_model=APIResponse[DataFileResponse], status_code=201)
async def create_data_file(
    project_id: int,
    req: DataFileCreate,
    current_user: User = Depends(get_current_user),  # noqa: B008
    member: ProjectMember = Depends(require_editor),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[DataFileResponse]:
    svc = DataFileService(db)
    df = await svc.create(project_id, current_user.id, req)
    return APIResponse.ok(data=DataFileResponse.model_validate(df))


@router.put("/{file_id}", response_model=APIResponse[DataFileResponse])
async def update_data_file(
    project_id: int,
    file_id: int,
    req: DataFileUpdate,
    current_user: User = Depends(get_current_user),  # noqa: B008
    member: ProjectMember = Depends(require_editor),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[DataFileResponse]:
    svc = DataFileService(db)
    df = await svc.update(file_id, req)
    return APIResponse.ok(data=DataFileResponse.model_validate(df))


@router.delete("/{file_id}", response_model=APIResponse[None])
async def delete_data_file(
    project_id: int,
    file_id: int,
    current_user: User = Depends(get_current_user),  # noqa: B008
    member: ProjectMember = Depends(require_editor),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[None]:
    svc = DataFileService(db)
    await svc.delete(file_id)
    return APIResponse.ok(message="Data file deleted")
