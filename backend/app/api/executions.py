from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.permissions import get_project_member
from app.models.execution import Execution
from app.models.project_member import ProjectMember
from app.schemas.common import APIResponse


class ExecutionResponse(BaseModel):
    id: int
    project_id: int
    plan_id: int | None
    status: str
    total_cases: int
    passed_cases: int
    failed_cases: int
    broken_cases: int
    duration_ms: float
    triggered_by: int
    trigger_type: str
    created_at: datetime

    model_config = {"from_attributes": True}


router = APIRouter(
    prefix="/api/v1/projects/{project_id}/executions", tags=["executions"]
)


@router.get("", response_model=APIResponse[list[ExecutionResponse]])
async def list_executions(
    project_id: int,
    member: ProjectMember = Depends(get_project_member),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[list[ExecutionResponse]]:
    result = await db.execute(
        select(Execution)
        .where(Execution.project_id == project_id)
        .order_by(Execution.created_at.desc())
        .limit(50)
    )
    items = list(result.scalars().all())
    return APIResponse.ok(data=[ExecutionResponse.model_validate(e) for e in items])
