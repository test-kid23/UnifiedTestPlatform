from datetime import datetime

from pydantic import BaseModel, Field


class PlanCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    case_ids: list[int] = Field(default_factory=list)
    retry_count: int = Field(0, ge=0, le=5)
    cron_expression: str | None = None
    setup_case_id: int | None = None


class PlanUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=255)
    description: str | None = None
    case_ids: list[int] | None = None
    retry_count: int | None = Field(None, ge=0, le=5)
    cron_expression: str | None = None
    setup_case_id: int | None = None


class PlanResponse(BaseModel):
    id: int
    project_id: int
    name: str
    description: str | None
    case_ids: list[int]
    retry_count: int
    cron_expression: str | None
    setup_case_id: int | None = None
    created_by: int
    updated_by: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
