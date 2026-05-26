from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.models.data_file import DataFile
from app.schemas.data_file import DataFileCreate, DataFileUpdate


class DataFileService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def list(self, project_id: int) -> list[DataFile]:
        result = await self.db.execute(
            select(DataFile)
            .where(DataFile.project_id == project_id)
            .order_by(DataFile.name)
        )
        return list(result.scalars().all())

    async def create(self, project_id: int, user_id: int, data: DataFileCreate) -> DataFile:
        df = DataFile(
            project_id=project_id,
            name=data.name,
            type=data.type,
            content=data.content,
            created_by=user_id,
        )
        self.db.add(df)
        await self.db.flush()
        await self.db.refresh(df)
        return df

    async def update(self, file_id: int, data: DataFileUpdate) -> DataFile:
        df = await self._get(file_id)
        if data.name is not None:
            df.name = data.name
        if data.content is not None:
            df.content = data.content
        await self.db.flush()
        await self.db.refresh(df)
        return df

    async def delete(self, file_id: int) -> None:
        df = await self._get(file_id)
        await self.db.delete(df)
        await self.db.flush()

    async def _get(self, file_id: int) -> DataFile:
        df = await self.db.get(DataFile, file_id)
        if df is None:
            raise NotFoundError("Data file not found")
        return df
