from pydantic import BaseModel


class CollectionCreate(BaseModel):
    name: str
    description: str | None = None
    case_ids: list[int] = []


class CollectionUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    case_ids: list[int] | None = None


class CollectionResponse(BaseModel):
    id: int
    project_id: int
    name: str
    description: str | None
    case_ids: list[int]
    created_by: int
    created_at: str
    updated_at: str

    model_config = {"from_attributes": True}
