import contextlib

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError
from app.models.environment_variable import EnvironmentVariable
from app.schemas.env_var import EnvVarCreate, EnvVarUpdate
from app.utils.crypto import decrypt_value, encrypt_value


class EnvVarService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def list(self, project_id: int) -> list[EnvironmentVariable]:
        result = await self.db.execute(
            select(EnvironmentVariable)
            .where(EnvironmentVariable.project_id == project_id)
            .order_by(EnvironmentVariable.key)
        )
        rows = list(result.scalars().all())
        # Decrypt values for response
        for row in rows:
            with contextlib.suppress(Exception):
                row.value = decrypt_value(row.value.encode())
        return rows

    async def create(self, project_id: int, data: EnvVarCreate) -> EnvironmentVariable:
        existing = await self.db.execute(
            select(EnvironmentVariable).where(
                EnvironmentVariable.project_id == project_id,
                EnvironmentVariable.key == data.key,
            )
        )
        if existing.scalar_one_or_none() is not None:
            raise ConflictError(f"Environment variable '{data.key}' already exists")

        encrypted = encrypt_value(data.value)
        var = EnvironmentVariable(
            project_id=project_id,
            key=data.key,
            value=encrypted.decode(),
            description=data.description,
        )
        self.db.add(var)
        await self.db.flush()
        await self.db.refresh(var)
        var.value = data.value  # return plaintext for response
        return var

    async def update(self, var_id: int, data: EnvVarUpdate) -> EnvironmentVariable:
        var = await self._get(var_id)
        if data.key is not None:
            var.key = data.key
        if data.value is not None:
            var.value = encrypt_value(data.value).decode()
        if data.description is not None:
            var.description = data.description
        await self.db.flush()
        await self.db.refresh(var)
        with contextlib.suppress(Exception):
            var.value = decrypt_value(var.value.encode())
        return var

    async def delete(self, var_id: int) -> None:
        var = await self._get(var_id)
        await self.db.delete(var)
        await self.db.flush()

    async def _get(self, var_id: int) -> EnvironmentVariable:
        result = await self.db.execute(
            select(EnvironmentVariable).where(EnvironmentVariable.id == var_id)
        )
        var = result.scalar_one_or_none()
        if var is None:
            raise NotFoundError("Environment variable not found")
        return var
