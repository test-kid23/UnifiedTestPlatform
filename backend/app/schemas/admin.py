from pydantic import BaseModel, Field


class AdminUserUpdate(BaseModel):
    role: str | None = Field(None, pattern=r"^(admin|user)$")
    is_active: bool | None = None


class AdminResetPassword(BaseModel):
    new_password: str | None = Field(None, min_length=8, max_length=128)


class UserProjectItem(BaseModel):
    project_id: int
    project_name: str
    role: str


class AdminUserResponse(BaseModel):
    id: int
    username: str
    email: str
    role: str
    is_active: bool
    created_at: str
    updated_at: str
    projects: list[UserProjectItem] = []

    model_config = {"from_attributes": True}
