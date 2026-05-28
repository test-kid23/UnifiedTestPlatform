from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import NotFoundError
from app.models.case_version import CaseVersion
from app.models.execution import Execution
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
        query = select(TestCase).where(
            TestCase.project_id == project_id
        ).options(selectinload(TestCase.creator))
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
            select(TestCase).where(TestCase.id == case_id).options(selectinload(TestCase.creator))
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
            self.db.expire(case, ["tag_associations"])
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

    async def create_case_execution(self, case_id: int, user_id: int) -> int:
        case = await self.get(case_id)
        execution = Execution(
            project_id=case.project_id,
            case_id=case_id,
            plan_id=None,
            status="pending",
            total_cases=1,
            triggered_by=user_id,
            trigger_type="manual",
        )
        self.db.add(execution)
        await self.db.flush()
        await self.db.refresh(execution)
        await self.db.commit()  # Ensure visible to background task
        audit = AuditService(self.db)
        await audit.log(user_id, case.project_id, "execute", "case", case.id, case.name)
        return execution.id

    async def run_case_execution(self, execution_id: int, case_id: int) -> None:
        """Background task: execute a single case and record results."""
        import json
        import time

        import structlog

        from app.core.db import AsyncSessionLocal
        from app.executor.common.engine import execute_plan
        from app.executor.common.events import CaseCompleted, StepCompleted, StepStarted
        from app.executor.common.loader import load_case
        from app.services.ws_manager import execution_ws

        logger = structlog.get_logger(__name__)

        try:
            async with AsyncSessionLocal() as session:
                case = await session.get(TestCase, case_id)
                execution = await session.get(Execution, execution_id)

                if case is None:
                    logger.error("Case not found in background task", case_id=case_id)
                    if execution:
                        execution.status = "broken"
                        execution.result_json = json.dumps(
                            [{"error": f"Case {case_id} not found"}]
                        )
                        await session.commit()
                        await execution_ws.broadcast(execution_id, {
                            "type": "case_completed",
                            "case_id": case_id,
                            "case_name": "",
                            "status": "broken",
                            "duration_ms": 0,
                            "summary": {},
                            "steps": [],
                            "error": f"Case {case_id} not found",
                        })
                    return

                if execution is None:
                    logger.error(
                        "Execution not found in background task",
                        execution_id=execution_id,
                    )
                    return

                execution.status = "running"
                await session.commit()
                logger.info("Execution started", execution_id=execution_id, case_id=case_id)
                await execution_ws.broadcast(execution_id, {
                    "type": "execution_started",
                    "case_id": case_id,
                    "case_name": case.name if case else "",
                })

                if not case.yaml_content:
                    execution.status = "broken"
                    execution.result_json = json.dumps([{"error": "Case has no YAML content"}])
                    await session.commit()
                    await execution_ws.broadcast(execution_id, {
                        "type": "case_completed",
                        "case_id": case_id,
                        "case_name": case.name,
                        "status": "broken",
                        "duration_ms": 0,
                        "summary": {},
                        "steps": [],
                        "error": "Case has no YAML content",
                    })
                    return

                try:
                    case_def = load_case(case.yaml_content)
                except Exception:
                    logger.warning("Failed to parse case YAML", case_id=case_id, exc_info=True)
                    execution.status = "broken"
                    execution.result_json = json.dumps([{"error": "Failed to parse YAML"}])
                    await session.commit()
                    await execution_ws.broadcast(execution_id, {
                        "type": "case_completed",
                        "case_id": case_id,
                        "case_name": "",
                        "status": "broken",
                        "duration_ms": 0,
                        "summary": {},
                        "steps": [],
                        "error": "Failed to parse YAML",
                    })
                    return

                from app.executor.common.case_utils import case_def_to_steps

                steps = case_def_to_steps(case_def)

                if not steps:
                    execution.status = "broken"
                    execution.result_json = json.dumps([{
                        "error": (
                            "Case has no steps defined. "
                            "Use 'steps:' list or 'request:' at top level."
                        ),
                    }])
                    await session.commit()
                    await execution_ws.broadcast(execution_id, {
                        "type": "case_completed",
                        "case_id": case_id,
                        "case_name": case.name,
                        "status": "broken",
                        "duration_ms": 0,
                        "summary": {},
                        "steps": [],
                        "error": "Case has no steps defined",
                    })
                    return

                case_dict = {
                    "id": case.id,
                    "name": case.name,
                    "type": case.type,
                    "steps": steps,
                    "variables": case_def.variables,
                }

                # 从数据库加载该项目环境变量并解密，注入执行上下文
                from app.models.environment_variable import EnvironmentVariable
                from app.utils.crypto import decrypt_value

                env_result = await session.execute(
                    select(EnvironmentVariable).where(
                        EnvironmentVariable.project_id == case.project_id
                    )
                )
                env_vars: dict[str, str] = {}
                for row in env_result.scalars().all():
                    try:
                        env_vars[row.key] = decrypt_value(row.value.encode())
                    except Exception:
                        env_vars[row.key] = row.value  # 解密失败时用原始值兜底

                from app.executor.common.event_handler import ExecutionEventHandler

                handler = ExecutionEventHandler(
                    execution_id=execution_id, session=session,
                    execution=execution, case_name=str(case_dict["name"]),
                )

                start = time.perf_counter()
                try:
                    async for event in execute_plan(execution_id, [case_dict], env_vars):
                        if isinstance(event, StepStarted):
                            await handler.handle_step_started(event, case.id)
                        elif isinstance(event, StepCompleted):
                            await handler.handle_step_completed(event, case.id)
                        elif isinstance(event, CaseCompleted):
                            elapsed = (time.perf_counter() - start) * 1000.0
                            execution.duration_ms = elapsed
                            await handler.handle_case_completed(event, case.id)
                except Exception as exc:
                    logger.error(
                        "Case execution failed",
                        execution_id=execution_id,
                        case_id=case_id,
                        error=str(exc),
                        exc_info=True,
                    )
                    elapsed = (time.perf_counter() - start) * 1000.0
                    execution.status = "broken"
                    execution.duration_ms = elapsed
                    execution.result_json = json.dumps([{
                        "case_id": case.id,
                        "case_name": case_dict["name"],
                        "status": "broken",
                        "duration_ms": elapsed,
                        "summary": {},
                        "error": str(exc),
                        "steps": handler.steps,
                    }])
                    await session.commit()
                    await execution_ws.broadcast(execution_id, {
                        "type": "case_completed",
                        "case_id": case_id,
                        "case_name": case_dict["name"],
                        "status": "broken",
                        "duration_ms": elapsed,
                        "summary": {},
                        "steps": handler.steps,
                        "error": str(exc),
                    })

        except Exception:
            logger.error(
                "Background task for case execution failed",
                execution_id=execution_id,
                exc_info=True,
            )
            # Try to update status to broken
            try:
                async with AsyncSessionLocal() as s:
                    exec_record = await s.get(Execution, execution_id)
                    if exec_record and exec_record.status in ("pending", "running"):
                        exec_record.status = "broken"
                        exec_record.result_json = json.dumps(
                            [{"error": "Background task failed to start"}]
                        )
                        await s.commit()
            except Exception:
                pass  # Last-resort recovery — nothing more we can do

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

    async def sync_legacy_tags(self, project_id: int) -> int:
        """One-time migration: sync old tags column to M2M table."""
        import structlog
        logger = structlog.get_logger(__name__)
        result = await self.db.execute(
            select(TestCase).where(
                TestCase.project_id == project_id,
                TestCase.tags.isnot(None),
                TestCase.tags != "",
            )
        )
        count = 0
        for case in result.scalars().all():
            tag_names = _parse_tags(case.tags)
            if tag_names:
                await self._sync_tags(case, tag_names)
                count += 1
        logger.info("Legacy tags synced", project_id=project_id, cases_migrated=count)
        await self.db.commit()
        return count


def _parse_tags(tags_str: str | None) -> list[str]:
    """Parse comma-separated tags string into a list."""
    if not tags_str:
        return []
    return [t.strip() for t in tags_str.split(",") if t.strip()]
