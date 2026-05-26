from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.models.case_version import CaseVersion
from app.models.tag import Tag, test_case_tags
from app.models.test_case import TestCase
from app.schemas.case import CaseCreate, CaseUpdate
from app.services.audit_service import AuditService


class CaseService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def list_cases(
        self,
        project_id: int,
        type_filter: str | None = None,
        tag_filter: str | None = None,
        search: str | None = None,
        page: int = 1,
        size: int = 20,
    ) -> tuple[list[TestCase], int]:
        query = select(TestCase).where(TestCase.project_id == project_id)
        count_query = select(func.count()).select_from(TestCase).where(
            TestCase.project_id == project_id
        )

        if type_filter:
            query = query.where(TestCase.type == type_filter)
            count_query = count_query.where(TestCase.type == type_filter)

        if tag_filter:
            tag_subquery = (
                select(test_case_tags.c.test_case_id)
                .join(Tag, Tag.id == test_case_tags.c.tag_id)
                .where(Tag.name == tag_filter)
            )
            query = query.where(TestCase.id.in_(tag_subquery))
            count_query = count_query.where(TestCase.id.in_(tag_subquery))

        if search:
            query = query.where(TestCase.name.contains(search))
            count_query = count_query.where(TestCase.name.contains(search))

        count_result = await self.db.execute(count_query)
        total = count_result.scalar() or 0

        offset = (page - 1) * size
        query = query.order_by(TestCase.created_at.desc()).offset(offset).limit(size)

        result = await self.db.execute(query)
        cases = list(result.scalars().all())

        return cases, total

    async def create(
        self, project_id: int, user_id: int, data: CaseCreate
    ) -> TestCase:
        tag_names = _parse_tags(data.tags)
        case = TestCase(
            project_id=project_id,
            name=data.name,
            type=data.type,
            description=data.description,
            yaml_content=data.yaml_content,
            tags=data.tags,
            version=1,
            is_latest=True,
            created_by=user_id,
            updated_by=user_id,
        )
        self.db.add(case)
        await self.db.flush()

        if tag_names:
            await self._sync_tags(case, tag_names)

        await self.db.refresh(case)
        audit = AuditService(self.db)
        await audit.log(user_id, project_id, "create", "case", case.id, data.name)
        return case

    async def get(self, case_id: int) -> TestCase:
        result = await self.db.execute(
            select(TestCase).where(TestCase.id == case_id)
        )
        case = result.scalar_one_or_none()
        if case is None:
            raise NotFoundError("Test case not found")
        return case

    async def update(
        self, case_id: int, user_id: int, data: CaseUpdate
    ) -> TestCase:
        case = await self.get(case_id)

        # Snapshot current state as a version before applying changes
        snapshot = CaseVersion(
            case_id=case.id,
            version=case.version,
            name=case.name,
            type=case.type,
            description=case.description,
            yaml_content=case.yaml_content,
            tags=case.tags,
            created_by=case.updated_by,
        )
        self.db.add(snapshot)

        if data.name is not None:
            case.name = data.name
        if data.description is not None:
            case.description = data.description
        if data.yaml_content is not None:
            case.yaml_content = data.yaml_content
        if data.tags is not None:
            case.tags = data.tags
            await self._sync_tags(case, _parse_tags(data.tags))
        case.updated_by = user_id
        case.version += 1
        await self.db.flush()
        await self.db.refresh(case)
        audit = AuditService(self.db)
        await audit.log(user_id, case.project_id, "update", "case", case.id, case.name)
        return case

    async def delete(self, case_id: int, user_id: int = 0) -> None:
        case = await self.get(case_id)
        project_id = case.project_id
        name = case.name
        await self.db.delete(case)
        await self.db.flush()
        if user_id:
            audit = AuditService(self.db)
            await audit.log(user_id, project_id, "delete", "case", case_id, name)

    async def get_versions(self, case_id: int) -> list[CaseVersion]:
        await self.get(case_id)  # ensure case exists
        result = await self.db.execute(
            select(CaseVersion)
            .where(CaseVersion.case_id == case_id)
            .order_by(CaseVersion.version.desc())
        )
        return list(result.scalars().all())

    async def get_version(self, case_id: int, version: int) -> CaseVersion:
        result = await self.db.execute(
            select(CaseVersion).where(
                CaseVersion.case_id == case_id,
                CaseVersion.version == version,
            )
        )
        snapshot = result.scalar_one_or_none()
        if snapshot is None:
            raise NotFoundError("Version not found")
        return snapshot

    async def _sync_tags(self, case: TestCase, tag_names: list[str]) -> None:
        """Sync M2M tag associations for a case."""
        # Remove old associations
        await self.db.execute(
            test_case_tags.delete().where(test_case_tags.c.test_case_id == case.id)
        )
        # Create new tags and associations
        for name in tag_names:
            tag = await self._get_or_create_tag(case.project_id, name)
            await self.db.execute(
                test_case_tags.insert().values(test_case_id=case.id, tag_id=tag.id)
            )

    async def _get_or_create_tag(self, project_id: int, name: str) -> Tag:
        result = await self.db.execute(
            select(Tag).where(Tag.project_id == project_id, Tag.name == name)
        )
        tag = result.scalar_one_or_none()
        if tag is None:
            tag = Tag(project_id=project_id, name=name)
            self.db.add(tag)
            await self.db.flush()
        return tag


def _parse_tags(tags_str: str | None) -> list[str]:
    """Parse comma-separated tags string into a list."""
    if not tags_str:
        return []
    return [t.strip() for t in tags_str.split(",") if t.strip()]
