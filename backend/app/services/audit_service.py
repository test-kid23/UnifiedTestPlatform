"""Audit logging service — records who did what on which resource."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_log import AuditLog


class AuditService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def log(
        self,
        user_id: int,
        project_id: int,
        action: str,
        resource_type: str,
        resource_id: int | None = None,
        detail: str | None = None,
    ) -> None:
        entry = AuditLog(
            user_id=user_id,
            project_id=project_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            detail=detail,
        )
        self.db.add(entry)
        await self.db.flush()

    async def list_logs(
        self,
        project_id: int,
        user_id: int | None = None,
        resource_type: str | None = None,
        action: str | None = None,
        page: int = 1,
        size: int = 20,
    ) -> tuple[list[AuditLog], int]:
        from sqlalchemy import func

        query = select(AuditLog).where(AuditLog.project_id == project_id)
        count_query = (
            select(func.count())
            .select_from(AuditLog)
            .where(AuditLog.project_id == project_id)
        )

        if user_id is not None:
            query = query.where(AuditLog.user_id == user_id)
            count_query = count_query.where(AuditLog.user_id == user_id)
        if resource_type:
            query = query.where(AuditLog.resource_type == resource_type)
            count_query = count_query.where(AuditLog.resource_type == resource_type)
        if action:
            query = query.where(AuditLog.action == action)
            count_query = count_query.where(AuditLog.action == action)

        count_result = await self.db.execute(count_query)
        total = count_result.scalar() or 0

        offset = (page - 1) * size
        query = query.order_by(AuditLog.created_at.desc()).offset(offset).limit(size)

        result = await self.db.execute(query)
        return list(result.scalars().all()), total
