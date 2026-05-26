from datetime import datetime

from pydantic import BaseModel, Field


class DataFileCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    type: str = Field(..., pattern=r"^(csv|yaml)$")
    content: str = Field(default="")


class DataFileUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=255)
    content: str | None = None


class DataFileResponse(BaseModel):
    id: int
    project_id: int
    name: str
    type: str
    content: str
    created_by: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
