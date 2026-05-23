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
from app.recorder.proxy_server import RecordingProxy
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
_proxy = RecordingProxy()
_recorded_steps: list[dict[str, Any]] = []


@router.get("/status", response_model=APIResponse[RecorderStatusResponse])
async def get_recorder_status(
    project_id: int,
    member: ProjectMember = Depends(get_project_member),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[RecorderStatusResponse]:
    """Get the current recording session status."""
    status = RecorderStatusResponse(
        is_recording=_ws_manager.is_recording,
        proxy_port=_proxy.port if _proxy.active else None,
        proxy_url=_proxy.proxy_url,
        steps_count=len(_recorded_steps),
        recorded_steps=list(_recorded_steps),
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
    """Start a recording session for the given target URL."""
    _recorded_steps.clear()
    _ws_manager.is_recording = True
    _ws_manager.proxy_port = req.port

    proxy_url = await _proxy.start(port=req.port)

    return APIResponse.ok(
        data={
            "proxy_url": proxy_url,
            "proxy_port": req.port,
            "target_url": req.target_url,
            "message": "Recording started. Configure your browser proxy to the proxy_url.",
        }
    )


@router.post("/stop", response_model=APIResponse[RecorderStopResponse])
async def stop_recording(
    project_id: int,
    current_user: User = Depends(get_current_user),  # noqa: B008
    member: ProjectMember = Depends(require_editor),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[RecorderStopResponse]:
    """Stop the current recording session and return captured steps."""
    await _proxy.stop()
    _ws_manager.is_recording = False

    steps = list(_recorded_steps)

    translator = ActionTranslator()
    yaml_content: str | None = None
    if steps:
        yaml_content = translator.generate_yaml(
            steps, name="Recorded Test", base_url=""
        )

    _recorded_steps.clear()

    return APIResponse.ok(
        data=RecorderStopResponse(steps=steps, yaml_content=yaml_content)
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
