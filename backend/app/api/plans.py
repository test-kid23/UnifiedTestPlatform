
from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.db import get_db
from app.core.permissions import get_project_member, require_editor
from app.models.project_member import ProjectMember
from app.models.user import User
from app.schemas.common import APIResponse
from app.schemas.plan import PlanCreate, PlanResponse, PlanUpdate
from app.services.plan_service import PlanService

router = APIRouter(
    prefix="/api/v1/projects/{project_id}/plans", tags=["plans"]
)


@router.get("", response_model=APIResponse[list[PlanResponse]])
async def list_plans(
    project_id: int,
    member: ProjectMember = Depends(get_project_member),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[list[PlanResponse]]:
    svc = PlanService(db)
    plans = await svc.list(project_id)
    return APIResponse.ok(data=[PlanResponse.model_validate(p) for p in plans])


@router.post("", response_model=APIResponse[PlanResponse], status_code=201)
async def create_plan(
    project_id: int,
    req: PlanCreate,
    current_user: User = Depends(get_current_user),  # noqa: B008
    member: ProjectMember = Depends(require_editor),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[PlanResponse]:
    svc = PlanService(db)
    plan = await svc.create(project_id, current_user.id, req)
    return APIResponse.ok(data=PlanResponse.model_validate(plan))


@router.get("/{plan_id}", response_model=APIResponse[PlanResponse])
async def get_plan(
    project_id: int,
    plan_id: int,
    member: ProjectMember = Depends(get_project_member),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[PlanResponse]:
    svc = PlanService(db)
    plan = await svc.get(plan_id)
    return APIResponse.ok(data=PlanResponse.model_validate(plan))


@router.put("/{plan_id}", response_model=APIResponse[PlanResponse])
async def update_plan(
    project_id: int,
    plan_id: int,
    req: PlanUpdate,
    current_user: User = Depends(get_current_user),  # noqa: B008
    member: ProjectMember = Depends(require_editor),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[PlanResponse]:
    svc = PlanService(db)
    plan = await svc.update(plan_id, current_user.id, req)
    return APIResponse.ok(data=PlanResponse.model_validate(plan))


@router.delete("/{plan_id}", response_model=APIResponse[None])
async def delete_plan(
    project_id: int,
    plan_id: int,
    current_user: User = Depends(get_current_user),  # noqa: B008
    member: ProjectMember = Depends(require_editor),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[None]:
    svc = PlanService(db)
    await svc.delete(plan_id, current_user.id)
    return APIResponse.ok(message="Plan deleted")


@router.post("/{plan_id}/execute", response_model=APIResponse[dict])
async def execute_plan(
    project_id: int,
    plan_id: int,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),  # noqa: B008
    member: ProjectMember = Depends(require_editor),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[dict]:
    svc = PlanService(db)
    execution_id = await svc.create_execution(plan_id, current_user.id)
    background_tasks.add_task(svc.run_execution, execution_id, plan_id)
    return APIResponse.ok(data={
        "execution_id": execution_id,
        "message": "Execution started",
    })
