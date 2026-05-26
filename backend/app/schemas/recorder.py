"""Schemas for the recorder API endpoints."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class RecorderStartRequest(BaseModel):
    """Request to start a recording session."""

    url: str = Field(..., description="The target website URL to record on")


class RecorderStatusResponse(BaseModel):
    """Current recording session status."""

    is_recording: bool
    steps_count: int = 0
    recorded_steps: list[dict[str, Any]] = Field(default_factory=list)


class RecorderStopResponse(BaseModel):
    """Response after stopping a recording session."""

    steps: list[dict[str, Any]] = Field(default_factory=list)
    yaml_content: str | None = None
    created_case_id: int | None = None
