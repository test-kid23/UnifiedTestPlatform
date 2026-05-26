"""Recorder API endpoints - start / stop / status / WebSocket streaming.

Recording state is managed via SessionManager (injected via Depends) rather
than module-level globals, ensuring per-project isolation and testability.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.db import get_db
from app.core.permissions import get_project_member, require_editor
from app.models.project_member import ProjectMember
from app.models.user import User
from app.recorder.session import SessionManager, get_session_manager
from app.recorder.translator import ActionTranslator
from app.schemas.common import APIResponse
from app.schemas.recorder import (
    RecorderStartRequest,
    RecorderStatusResponse,
    RecorderStopResponse,
)

router = APIRouter(
    prefix="/api/v1/projects/{project_id}/recorder", tags=["recorder"]
)


@router.get("/status", response_model=APIResponse[RecorderStatusResponse])
async def get_recorder_status(
    project_id: int,
    member: ProjectMember = Depends(get_project_member),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
    mgr: SessionManager = Depends(get_session_manager),  # noqa: B008
) -> APIResponse[RecorderStatusResponse]:
    """Get the current recording session status."""
    session = mgr.get(project_id)
    if session is None:
        return APIResponse.ok(data=RecorderStatusResponse(
            is_recording=False, steps_count=0, recorded_steps=[],
        ))
    browser_steps = await session.recorder.get_steps()
    all_steps = browser_steps + session.steps
    return APIResponse.ok(data=RecorderStatusResponse(
        is_recording=session.is_recording,
        steps_count=len(all_steps),
        recorded_steps=list(all_steps),
    ))


@router.post("/start", response_model=APIResponse[dict[str, Any]])
async def start_recording(
    project_id: int,
    req: RecorderStartRequest,
    current_user: User = Depends(get_current_user),  # noqa: B008
    member: ProjectMember = Depends(require_editor),  # noqa: B008
    mgr: SessionManager = Depends(get_session_manager),  # noqa: B008
) -> APIResponse[dict[str, Any]]:
    """Start a recording session: launch Playwright browser and begin capturing."""
    session = mgr.get_or_create(project_id)
    session.reset()
    session.steps.clear()
    session.is_recording = True
    session.target_url = req.url
    session.started_by = current_user.id

    await session.recorder.start(url=req.url, ws_manager=session.ws_manager)

    return APIResponse.ok(data={
        "target_url": req.url,
        "message": (
            "Recording started. Playwright browser launched "
            "- operate in the browser window."
        ),
    })


@router.post("/stop", response_model=APIResponse[RecorderStopResponse])
async def stop_recording(
    project_id: int,
    current_user: User = Depends(get_current_user),  # noqa: B008
    member: ProjectMember = Depends(require_editor),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
    mgr: SessionManager = Depends(get_session_manager),  # noqa: B008
    save_as_case: bool = Query(False),
    case_name: str | None = Query(None),
) -> APIResponse[RecorderStopResponse]:
    """Stop the current recording session."""
    session = mgr.get_or_create(project_id)

    browser_steps = await session.recorder.stop()
    session.is_recording = False

    all_steps = browser_steps + session.steps

    translator = ActionTranslator()
    yaml_content: str | None = None
    if all_steps:
        yaml_content = translator.generate_yaml(
            all_steps, name=case_name or "Recorded Test", base_url=""
        )

    session.steps.clear()

    created_case_id: int | None = None
    if save_as_case and yaml_content:
        from app.schemas.case import CaseCreate
        from app.services.case_service import CaseService
        svc = CaseService(db)
        case = await svc.create(
            CaseCreate(
                name=case_name or "Recorded Test",
                type="ui",
                yaml_content=yaml_content,
            ),
            project_id=project_id,
            user_id=current_user.id,
        )
        created_case_id = case.id

    return APIResponse.ok(data=RecorderStopResponse(
        steps=all_steps,
        yaml_content=yaml_content,
        created_case_id=created_case_id,
    ))


@router.websocket("/ws")
async def recorder_websocket(
    websocket: WebSocket,
    project_id: int,
) -> None:
    """WebSocket endpoint for real-time recording event streaming.

    Authenticates via token query parameter before accepting the connection.
    """
    token = websocket.query_params.get("token")
    if token is None:
        await websocket.close(code=4001, reason="Missing authentication token")
        return

    from app.core.security import decode_access_token
    user_id = decode_access_token(token)
    if user_id is None:
        await websocket.close(code=4001, reason="Invalid or expired token")
        return

    # WebSocket endpoints cannot use Depends — get the session manager directly
    mgr = get_session_manager()
    session = mgr.get_or_create(project_id)

    await session.ws_manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_json()
            event_type = data.get("type", "step_recorded")
            if event_type == "step_recorded":
                step = data.get("data", data)
                session.steps.append(step)
                await session.ws_manager.broadcast("step_recorded", step)
    except WebSocketDisconnect:
        session.ws_manager.disconnect(websocket)
    except Exception:
        session.ws_manager.disconnect(websocket)
