from datetime import datetime

from pydantic import BaseModel, Field


class EnvVarCreate(BaseModel):
    key: str = Field(..., min_length=1, max_length=255)
    value: str = Field(..., min_length=1)
    description: str | None = None


class EnvVarUpdate(BaseModel):
    key: str | None = Field(None, min_length=1, max_length=255)
    value: str | None = None
    description: str | None = None


class EnvVarResponse(BaseModel):
    id: int
    project_id: int
    key: str
    value: str  # decrypted for API response (masked in frontend)
    description: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
