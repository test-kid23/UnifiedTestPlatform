from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.permissions import get_project_member
from app.models.project_member import ProjectMember
from app.schemas.common import APIResponse
from app.services.audit_service import AuditService

router = APIRouter(
    prefix="/api/v1/projects/{project_id}/audit-logs", tags=["audit-logs"]
)


@router.get("")
async def list_audit_logs(
    project_id: int,
    member: ProjectMember = Depends(get_project_member),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
    resource_type: str | None = None,
    action: str | None = None,
    user_id: int | None = None,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
) -> dict:
    service = AuditService(db)
    logs, total = await service.list_logs(
        project_id=project_id,
        resource_type=resource_type,
        action=action,
        user_id=user_id,
        page=page,
        size=size,
    )
    items = [
        {
            "id": log.id,
            "user_id": log.user_id,
            "project_id": log.project_id,
            "action": log.action,
            "resource_type": log.resource_type,
            "resource_id": log.resource_id,
            "detail": log.detail,
            "created_at": log.created_at.isoformat(),
        }
        for log in logs
    ]
    return APIResponse.ok(
        data={
            "items": items,
            "total": total,
            "page": page,
            "size": size,
            "has_more": (page * size) < total,
        }
    ).model_dump()
