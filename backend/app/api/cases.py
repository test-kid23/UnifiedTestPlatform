from typing import Any

from fastapi import APIRouter, BackgroundTasks, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.db import get_db
from app.core.permissions import get_project_member, require_editor, require_owner
from app.models.project_member import ProjectMember
from app.models.tag import Tag
from app.models.user import User
from app.schemas.case import CaseCreate, CaseResponse, CaseUpdate, CaseVersionResponse
from app.schemas.common import APIResponse, PaginatedResponse
from app.services.case_service import CaseService

router = APIRouter(
    prefix="/api/v1/projects/{project_id}/cases", tags=["cases"]
)


@router.get("", response_model=APIResponse[PaginatedResponse[CaseResponse]])
async def list_cases(
    project_id: int,
    member: ProjectMember = Depends(get_project_member),
    db: AsyncSession = Depends(get_db),
    type: str | None = Query(None, alias="type"),
    tag: str | None = Query(None, alias="tag"),
    search: str | None = None,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
) -> APIResponse[PaginatedResponse[CaseResponse]]:
    service = CaseService(db)
    cases, total = await service.list_cases(
        project_id=project_id,
        type_filter=type,
        tag_filter=tag,
        search=search,
        page=page,
        size=size,
    )
    return APIResponse.ok(
        data=PaginatedResponse(
            items=[
                _case_to_response(c) for c in cases
            ],
            total=total,
            page=page,
            size=size,
            has_more=(page * size) < total,
        )
    )


@router.post("", response_model=APIResponse[CaseResponse], status_code=201)
async def create_case(
    project_id: int,
    req: CaseCreate,
    current_user: User = Depends(get_current_user),  # noqa: B008
    member: ProjectMember = Depends(require_editor),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[CaseResponse]:
    service = CaseService(db)
    case = await service.create(project_id, current_user.id, req)
    return APIResponse.ok(data=_case_to_response(case))


@router.get("/tags", response_model=APIResponse[list[str]])
async def list_tags(
    project_id: int,
    member: ProjectMember = Depends(get_project_member),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[list[str]]:
    result = await db.execute(
        select(Tag.name)
        .where(Tag.project_id == project_id)
        .order_by(Tag.name)
    )
    return APIResponse.ok(data=list(result.scalars().all()))


@router.get("/{case_id}", response_model=APIResponse[CaseResponse])
async def get_case(
    project_id: int,
    case_id: int,
    member: ProjectMember = Depends(get_project_member),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[CaseResponse]:
    service = CaseService(db)
    case = await service.get(case_id)
    return APIResponse.ok(data=_case_to_response(case))


@router.put("/{case_id}", response_model=APIResponse[CaseResponse])
async def update_case(
    project_id: int,
    case_id: int,
    req: CaseUpdate,
    current_user: User = Depends(get_current_user),  # noqa: B008
    member: ProjectMember = Depends(require_editor),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[CaseResponse]:
    service = CaseService(db)
    case = await service.update(case_id, current_user.id, req)
    return APIResponse.ok(data=_case_to_response(case))


@router.delete("/{case_id}", response_model=APIResponse[None])
async def delete_case(
    project_id: int,
    case_id: int,
    member: ProjectMember = Depends(require_owner),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[None]:
    service = CaseService(db)
    await service.delete(case_id, member.user_id)
    return APIResponse.ok(message="Test case deleted")


@router.post("/{case_id}/execute", response_model=APIResponse[dict[str, Any]])
async def execute_case(
    project_id: int,
    case_id: int,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),  # noqa: B008
    member: ProjectMember = Depends(require_editor),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[dict[str, Any]]:
    svc = CaseService(db)
    execution_id = await svc.create_case_execution(case_id, current_user.id)
    background_tasks.add_task(svc.run_case_execution, execution_id, case_id)
    return APIResponse.ok(data={
        "execution_id": execution_id,
        "message": "Case execution started",
    })


@router.get(
    "/{case_id}/versions",
    response_model=APIResponse[list[CaseVersionResponse]],
)
async def list_case_versions(
    project_id: int,
    case_id: int,
    member: ProjectMember = Depends(get_project_member),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[list[CaseVersionResponse]]:
    service = CaseService(db)
    versions = await service.get_versions(case_id)
    return APIResponse.ok(
        data=[CaseVersionResponse.model_validate(v) for v in versions]
    )


@router.get(
    "/{case_id}/versions/{version}",
    response_model=APIResponse[CaseVersionResponse],
)
async def get_case_version(
    project_id: int,
    case_id: int,
    version: int,
    member: ProjectMember = Depends(get_project_member),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[CaseVersionResponse]:
    service = CaseService(db)
    snapshot = await service.get_version(case_id, version)
    return APIResponse.ok(data=CaseVersionResponse.model_validate(snapshot))


def _case_to_response(case) -> CaseResponse:
    """Build CaseResponse with tag_names from M2M association."""
    tag_names = [t.name for t in (case.tag_associations or [])] \
        if hasattr(case, "tag_associations") else []
    resp = CaseResponse.model_validate(case)
    resp.tag_names = tag_names if tag_names else (
        [t.strip() for t in (case.tags or "").split(",") if t.strip()]
    )
    resp.created_by_username = case.creator.username if case.creator else "未知用户"
    return resp
