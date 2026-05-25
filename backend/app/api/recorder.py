"""Recorder API endpoints - start / stop / status / WebSocket streaming."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.db import get_db
from app.core.permissions import get_project_member, require_editor
from app.models.project_member import ProjectMember
from app.models.user import User
from app.recorder.proxy_server import RecorderBrowser
from app.recorder.translator import ActionTranslator
from app.recorder.ws_manager import WebSocketManager
from app.schemas.common import APIResponse
from app.schemas.recorder import (
    RecorderStartRequest,
    RecorderStatusResponse,
    RecorderStopResponse,
)

router = APIRouter(
    prefix="/api/v1/projects/{project_id}/recorder", tags=["recorder"]
)

# Module-level shared state
_ws_manager = WebSocketManager()
_recorder = RecorderBrowser()
_recorded_steps: list[dict[str, Any]] = []


@router.get("/status", response_model=APIResponse[RecorderStatusResponse])
async def get_recorder_status(
    project_id: int,
    member: ProjectMember = Depends(get_project_member),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[RecorderStatusResponse]:
    """Get the current recording session status."""
    steps = await _recorder.get_steps()
    all_steps = steps + _recorded_steps
    status = RecorderStatusResponse(
        is_recording=_ws_manager.is_recording,
        steps_count=len(all_steps),
        recorded_steps=list(all_steps),
    )
    return APIResponse.ok(data=status)


@router.post("/start", response_model=APIResponse[dict[str, Any]])
async def start_recording(
    project_id: int,
    req: RecorderStartRequest,
    current_user: User = Depends(get_current_user),  # noqa: B008
    member: ProjectMember = Depends(require_editor),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[dict[str, Any]]:
    """Start a recording session: launch Playwright browser and begin capturing."""
    _recorded_steps.clear()
    _ws_manager.is_recording = True

    await _recorder.start(url=req.url, ws_manager=_ws_manager)

    return APIResponse.ok(
        data={
            "target_url": req.url,
            "message": (
                "Recording started. Playwright browser launched "
                "- operate in the browser window."
            ),
        }
    )


@router.post("/stop", response_model=APIResponse[RecorderStopResponse])
async def stop_recording(
    project_id: int,
    current_user: User = Depends(get_current_user),  # noqa: B008
    member: ProjectMember = Depends(require_editor),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[RecorderStopResponse]:
    """Stop the current recording session, close browser, and return captured steps."""
    browser_steps = await _recorder.stop()
    _ws_manager.is_recording = False

    # Merge browser-captured steps with any WebSocket-received steps
    all_steps = browser_steps + _recorded_steps

    translator = ActionTranslator()
    yaml_content: str | None = None
    if all_steps:
        yaml_content = translator.generate_yaml(
            all_steps, name="Recorded Test", base_url=""
        )

    _recorded_steps.clear()

    return APIResponse.ok(
        data=RecorderStopResponse(steps=all_steps, yaml_content=yaml_content)
    )


@router.websocket("/ws")
async def recorder_websocket(
    websocket: WebSocket,
    project_id: int,
) -> None:
    """WebSocket endpoint for real-time recording event streaming."""
    await _ws_manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_json()
            event_type = data.get("type", "step_recorded")
            if event_type == "step_recorded":
                step = data.get("data", data)
                _recorded_steps.append(step)
                await _ws_manager.broadcast("step_recorded", step)
    except WebSocketDisconnect:
        _ws_manager.disconnect(websocket)
    except Exception:
        _ws_manager.disconnect(websocket)
