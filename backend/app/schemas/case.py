from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class CaseCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    type: Literal["api", "ui", "mixed"]
    description: str | None = None
    yaml_content: str | None = None
    tags: str | None = None  # "smoke,p0"


class CaseUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=255)
    description: str | None = None
    yaml_content: str | None = None
    tags: str | None = None


class CaseResponse(BaseModel):
    id: int
    project_id: int
    name: str
    type: str
    description: str | None
    yaml_content: str | None
    tags: str | None
    tag_names: list[str] = []
    version: int
    is_latest: bool
    created_by: int
    updated_by: int
    created_by_username: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class CaseVersionResponse(BaseModel):
    id: int
    case_id: int
    version: int
    name: str
    type: str
    description: str | None
    yaml_content: str | None
    tags: str | None
    created_by: int
    created_at: datetime

    model_config = {"from_attributes": True}
