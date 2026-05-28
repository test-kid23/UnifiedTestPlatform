from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.db import get_db
from app.core.permissions import get_project_member, require_editor, require_owner
from app.models.project_member import ProjectMember
from app.models.user import User
from app.schemas.collection import CollectionCreate, CollectionUpdate
from app.schemas.common import APIResponse
from app.services.collection_service import CollectionService

router = APIRouter(
    prefix="/api/v1/projects/{project_id}/collections", tags=["collections"]
)


def _to_response(c: object) -> dict:
    return {
        "id": c.id,
        "project_id": c.project_id,
        "name": c.name,
        "description": c.description,
        "case_ids": c.case_ids,
        "created_by": c.created_by,
        "created_at": c.created_at.isoformat(),
        "updated_at": c.updated_at.isoformat(),
    }


@router.get("", response_model=APIResponse[list[dict]])
async def list_collections(
    project_id: int,
    member: ProjectMember = Depends(get_project_member),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[list[dict]]:
    svc = CollectionService(db)
    items = await svc.list(project_id)
    return APIResponse.ok(data=[_to_response(c) for c in items])


@router.post("", response_model=APIResponse[dict], status_code=201)
async def create_collection(
    project_id: int,
    req: CollectionCreate,
    current_user: User = Depends(get_current_user),  # noqa: B008
    member: ProjectMember = Depends(require_editor),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[dict]:
    svc = CollectionService(db)
    collection = await svc.create(project_id, current_user.id, req)
    return APIResponse.ok(data=_to_response(collection))


@router.get("/{collection_id}", response_model=APIResponse[dict])
async def get_collection(
    project_id: int,
    collection_id: int,
    member: ProjectMember = Depends(get_project_member),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[dict]:
    svc = CollectionService(db)
    collection = await svc.get(collection_id)
    return APIResponse.ok(data=_to_response(collection))


@router.put("/{collection_id}", response_model=APIResponse[dict])
async def update_collection(
    project_id: int,
    collection_id: int,
    req: CollectionUpdate,
    current_user: User = Depends(get_current_user),  # noqa: B008
    member: ProjectMember = Depends(require_editor),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[dict]:
    svc = CollectionService(db)
    collection = await svc.update(collection_id, req)
    return APIResponse.ok(data=_to_response(collection))


@router.delete("/{collection_id}", response_model=APIResponse[None])
async def delete_collection(
    project_id: int,
    collection_id: int,
    member: ProjectMember = Depends(require_owner),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[None]:
    svc = CollectionService(db)
    await svc.delete(collection_id)
    return APIResponse.ok(message="Collection deleted")
