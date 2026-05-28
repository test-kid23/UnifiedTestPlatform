import json
from datetime import datetime

from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.exceptions import NotFoundError
from app.core.permissions import get_project_member
from app.models.execution import Execution
from app.models.project_member import ProjectMember
from app.schemas.common import APIResponse
from app.services.ws_manager import execution_ws


class ExecutionResponse(BaseModel):
    id: int
    project_id: int
    plan_id: int | None
    case_id: int | None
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


@router.get("/{execution_id}", response_model=APIResponse[dict])
async def get_execution_detail(
    project_id: int,
    execution_id: int,
    member: ProjectMember = Depends(get_project_member),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[dict]:
    result = await db.execute(
        select(Execution).where(
            Execution.id == execution_id,
            Execution.project_id == project_id,
        )
    )
    execution = result.scalar_one_or_none()
    if execution is None:
        raise NotFoundError("Execution not found")

    cases = json.loads(execution.result_json) if execution.result_json else []
    if not isinstance(cases, list):
        cases = []
    return APIResponse.ok(data={
        "id": execution.id,
        "project_id": execution.project_id,
        "plan_id": execution.plan_id,
        "case_id": execution.case_id,
        "status": execution.status,
        "total_cases": execution.total_cases,
        "passed_cases": execution.passed_cases,
        "failed_cases": execution.failed_cases,
        "broken_cases": execution.broken_cases,
        "duration_ms": execution.duration_ms,
        "triggered_by": execution.triggered_by,
        "trigger_type": execution.trigger_type,
        "created_at": execution.created_at.isoformat(),
        "cases": cases,
    })


@router.get("", response_model=APIResponse[list[ExecutionResponse]])
async def list_executions(
    project_id: int,
    limit: int = Query(200, ge=1, le=500),
    member: ProjectMember = Depends(get_project_member),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[list[ExecutionResponse]]:
    result = await db.execute(
        select(Execution)
        .where(Execution.project_id == project_id)
        .order_by(Execution.created_at.desc())
        .limit(limit)
    )
    items = list(result.scalars().all())
    return APIResponse.ok(data=[ExecutionResponse.model_validate(e) for e in items])


@router.websocket("/{execution_id}/ws")
async def execution_websocket(
    websocket: WebSocket,
    project_id: int,
    execution_id: int,
) -> None:
    """Stream real-time execution events via WebSocket.

    Clients connect here instead of polling GET /{execution_id}.
    Events are pushed as JSON: {"type": "step_started", "step": {...}} etc.
    """
    await execution_ws.connect(execution_id, websocket)
    try:
        while True:
            # Keep connection alive; server pushes events via broadcast()
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        execution_ws.disconnect(execution_id, websocket)
