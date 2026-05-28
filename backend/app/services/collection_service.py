from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.models.case_collection import CaseCollection
from app.schemas.collection import CollectionCreate, CollectionUpdate


class CollectionService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def list(self, project_id: int) -> list[CaseCollection]:
        result = await self.db.execute(
            select(CaseCollection)
            .where(CaseCollection.project_id == project_id)
            .order_by(CaseCollection.created_at.desc())
        )
        return list(result.scalars().all())

    async def create(
        self, project_id: int, user_id: int, data: CollectionCreate
    ) -> CaseCollection:
        collection = CaseCollection(
            project_id=project_id,
            name=data.name,
            description=data.description,
            created_by=user_id,
        )
        if data.case_ids:
            collection.case_ids = data.case_ids
        self.db.add(collection)
        await self.db.flush()
        await self.db.refresh(collection)
        return collection

    async def get(self, collection_id: int) -> CaseCollection:
        result = await self.db.execute(
            select(CaseCollection).where(CaseCollection.id == collection_id)
        )
        collection = result.scalar_one_or_none()
        if collection is None:
            raise NotFoundError("Collection not found")
        return collection

    async def update(
        self, collection_id: int, data: CollectionUpdate
    ) -> CaseCollection:
        collection = await self.get(collection_id)
        if data.name is not None:
            collection.name = data.name
        if data.description is not None:
            collection.description = data.description
        if data.case_ids is not None:
            collection.case_ids = data.case_ids
        await self.db.flush()
        await self.db.refresh(collection)
        return collection

    async def delete(self, collection_id: int) -> None:
        collection = await self.get(collection_id)
        await self.db.delete(collection)
        await self.db.flush()
