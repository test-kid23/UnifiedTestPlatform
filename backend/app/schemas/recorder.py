"""Schemas for the recorder API endpoints."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class RecorderStartRequest(BaseModel):
    """Request to start a recording session."""

    target_url: str = Field(..., description="The target website URL to record on")
    port: int = Field(default=8888, ge=1024, le=65535, description="Proxy port")


class RecorderStatusResponse(BaseModel):
    """Current recording session status."""

    is_recording: bool
    proxy_port: int | None = None
    proxy_url: str | None = None
    steps_count: int = 0
    recorded_steps: list[dict[str, Any]] = Field(default_factory=list)


class RecorderStopResponse(BaseModel):
    """Response after stopping a recording session."""

    steps: list[dict[str, Any]] = Field(default_factory=list)
    yaml_content: str | None = None
