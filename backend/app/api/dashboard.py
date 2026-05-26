from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.permissions import get_project_member
from app.models.execution import Execution
from app.models.project_member import ProjectMember
from app.models.test_case import TestCase
from app.models.test_plan import TestPlan
from app.schemas.common import APIResponse


class DashboardStats(BaseModel):
    total_cases: int = 0
    total_plans: int = 0
    total_executions: int = 0
    pass_rate: float = 0.0
    recent_executions: list[dict] = []


router = APIRouter(
    prefix="/api/v1/projects/{project_id}/dashboard", tags=["dashboard"]
)


@router.get("/stats", response_model=APIResponse[DashboardStats])
async def get_dashboard_stats(
    project_id: int,
    member: ProjectMember = Depends(get_project_member),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[DashboardStats]:
    # Count cases
    case_count = await db.scalar(
        select(func.count()).select_from(TestCase).where(TestCase.project_id == project_id)
    ) or 0

    # Count plans
    plan_count = await db.scalar(
        select(func.count()).select_from(TestPlan).where(TestPlan.project_id == project_id)
    ) or 0

    # Execution stats
    exec_count = await db.scalar(
        select(func.count()).select_from(Execution).where(Execution.project_id == project_id)
    ) or 0

    passed = await db.scalar(
        select(func.count()).select_from(Execution).where(
            Execution.project_id == project_id, Execution.status == "passed"
        )
    ) or 0

    pass_rate = (passed / exec_count * 100) if exec_count > 0 else 0.0

    # Recent executions
    recent = await db.execute(
        select(Execution)
        .where(Execution.project_id == project_id)
        .order_by(Execution.created_at.desc())
        .limit(10)
    )
    recent_list = [
        {
            "id": e.id, "status": e.status, "total_cases": e.total_cases,
            "passed_cases": e.passed_cases, "failed_cases": e.failed_cases,
            "duration_ms": e.duration_ms, "created_at": e.created_at.isoformat(),
        }
        for e in recent.scalars().all()
    ]

    return APIResponse.ok(data=DashboardStats(
        total_cases=case_count,
        total_plans=plan_count,
        total_executions=exec_count,
        pass_rate=round(pass_rate, 1),
        recent_executions=recent_list,
    ))
