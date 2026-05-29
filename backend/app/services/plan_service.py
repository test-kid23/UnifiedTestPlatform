import json
import time
from typing import TYPE_CHECKING

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.models.execution import Execution
from app.models.test_case import TestCase
from app.models.test_plan import TestPlan
from app.schemas.plan import PlanCreate, PlanUpdate
from app.services.audit_service import AuditService
from app.services.report_service import ReportService

if TYPE_CHECKING:
    from app.executor.common.event_handler import ExecutionEventHandler


def _get_or_create_handler(
    case_id: int,
    execution_id: int,
    session: AsyncSession,
    execution: Execution,
    case_name: str,
    handlers: dict[int, "ExecutionEventHandler"],
) -> "ExecutionEventHandler":
    """Get or create an ExecutionEventHandler for a given case within a plan run."""
    from app.executor.common.event_handler import ExecutionEventHandler

    if case_id not in handlers:
        handlers[case_id] = ExecutionEventHandler(
            execution_id=execution_id,
            session=session,
            execution=execution,
            case_name=case_name,
        )
    return handlers[case_id]


class PlanService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def list(self, project_id: int) -> list[TestPlan]:
        result = await self.db.execute(
            select(TestPlan)
            .where(TestPlan.project_id == project_id)
            .order_by(TestPlan.created_at.desc())
        )
        return list(result.scalars().all())

    async def get(self, plan_id: int) -> TestPlan:
        plan = await self.db.get(TestPlan, plan_id)
        if plan is None:
            raise NotFoundError("Test plan not found")
        return plan

    async def create(self, project_id: int, user_id: int, data: PlanCreate) -> TestPlan:
        plan = TestPlan(
            project_id=project_id,
            name=data.name,
            description=data.description,
            case_ids=data.case_ids,
            retry_count=data.retry_count,
            cron_expression=data.cron_expression,
            setup_case_id=data.setup_case_id,
            created_by=user_id,
            updated_by=user_id,
        )
        self.db.add(plan)
        await self.db.flush()
        await self.db.refresh(plan)
        audit = AuditService(self.db)
        await audit.log(user_id, project_id, "create", "plan", plan.id, data.name)
        return plan

    async def update(self, plan_id: int, user_id: int, data: PlanUpdate) -> TestPlan:
        plan = await self.get(plan_id)
        update_dict = data.model_dump(exclude_unset=True)

        if "name" in update_dict and update_dict["name"] is not None:
            plan.name = update_dict["name"]
        if "description" in update_dict:
            plan.description = update_dict["description"]
        if "case_ids" in update_dict and update_dict["case_ids"] is not None:
            plan.case_ids = update_dict["case_ids"]
        if "retry_count" in update_dict and update_dict["retry_count"] is not None:
            plan.retry_count = update_dict["retry_count"]
        if "cron_expression" in update_dict:
            plan.cron_expression = update_dict["cron_expression"]
        if "setup_case_id" in update_dict:
            plan.setup_case_id = update_dict["setup_case_id"]

        plan.updated_by = user_id
        await self.db.flush()
        await self.db.refresh(plan)
        audit = AuditService(self.db)
        await audit.log(user_id, plan.project_id, "update", "plan", plan.id, plan.name)
        return plan

    async def delete(self, plan_id: int, user_id: int = 0) -> None:
        plan = await self.get(plan_id)
        project_id = plan.project_id
        name = plan.name
        await self.db.delete(plan)
        await self.db.flush()
        if user_id:
            audit = AuditService(self.db)
            await audit.log(user_id, project_id, "delete", "plan", plan_id, name)

    async def create_execution(self, plan_id: int, user_id: int) -> int:
        plan = await self.get(plan_id)
        case_count = len(plan.case_ids)
        execution = Execution(
            project_id=plan.project_id,
            plan_id=plan_id,
            status="pending",
            total_cases=case_count,
            triggered_by=user_id,
            trigger_type="manual",
        )
        self.db.add(execution)
        await self.db.flush()
        await self.db.refresh(execution)
        await self.db.commit()  # Ensure visible to background task
        audit = AuditService(self.db)
        await audit.log(user_id, plan.project_id, "execute", "plan", plan.id, plan.name)
        return execution.id

    async def run_execution(self, execution_id: int, plan_id: int) -> None:
        """Background task: execute plan cases and record results.

        Uses a synchronous approach suitable for FastAPI BackgroundTasks.
        """
        # Re-fetch in background (new session)
        from app.core.db import AsyncSessionLocal
        from app.executor.common.allure_writer import AllureWriter
        from app.executor.common.engine import execute_plan
        from app.executor.common.event_handler import ExecutionEventHandler
        from app.executor.common.events import CaseCompleted, StepCompleted, StepStarted
        from app.executor.common.loader import load_case
        async with AsyncSessionLocal() as session:
            plan = await session.get(TestPlan, plan_id)
            execution = await session.get(Execution, execution_id)
            if plan is None or execution is None:
                return

            execution.status = "running"
            await session.commit()

            allure_writer = AllureWriter(execution_id=str(execution_id))

            # 从数据库加载该项目环境变量（只查询一次，所有用例共享）
            from app.models.environment_variable import EnvironmentVariable
            from app.utils.crypto import decrypt_value

            env_result = await session.execute(
                select(EnvironmentVariable).where(
                    EnvironmentVariable.project_id == plan.project_id
                )
            )
            env_vars: dict[str, str] = {}
            for row in env_result.scalars().all():
                try:
                    env_vars[row.key] = decrypt_value(row.value.encode())
                except Exception:
                    env_vars[row.key] = row.value  # 解密失败时用原始值兜底

            # ── Setup case: run once, share extracted vars as plan_vars ──
            shared_plan_vars: dict[str, object] = {}

            if plan.setup_case_id:
                setup_case = await session.get(TestCase, plan.setup_case_id)
                if setup_case and setup_case.yaml_content:
                    try:
                        setup_def = load_case(setup_case.yaml_content)
                        from app.executor.common.case_utils import case_def_to_steps

                        setup_steps = case_def_to_steps(setup_def)
                        if setup_steps:
                            setup_dict = {
                                "id": setup_case.id,
                                "name": setup_case.name,
                                "type": setup_case.type,
                                "steps": setup_steps,
                                "variables": setup_def.variables,
                            }
                            async for event in execute_plan(
                                execution_id, [setup_dict], env_vars, plan_vars={},
                                sinks=[allure_writer],
                            ):
                                if isinstance(event, CaseCompleted):
                                    shared_plan_vars = dict(event.extracted_vars)
                                    if event.status != "passed":
                                        execution.status = "broken"
                                        execution.result_json = json.dumps({
                                            "error": f"Setup case failed: {event.status}"
                                        })
                                        await session.commit()
                                        return
                    except Exception:
                        execution.status = "broken"
                        execution.result_json = json.dumps({
                            "error": "Setup case YAML parse failed"
                        })
                        await session.commit()
                        return

            # Load cases from DB
            cases = []
            if plan.case_ids:
                result = await session.execute(
                    select(TestCase).where(TestCase.id.in_(plan.case_ids))
                )
                db_cases = list(result.scalars().all())
                for tc in db_cases:
                    if tc.yaml_content:
                        try:
                            case_def = load_case(tc.yaml_content)
                            from app.executor.common.case_utils import case_def_to_steps

                            steps = case_def_to_steps(case_def)
                            if not steps:
                                continue  # Skip cases with no steps
                            case_dict = {
                                "id": tc.id,
                                "name": tc.name,
                                "type": tc.type,
                                "steps": steps,
                                "variables": case_def.variables,
                            }
                            cases.append(case_dict)
                        except Exception:
                            pass  # Skip unparseable cases

            if not cases:
                execution.status = "broken"
                execution.result_json = json.dumps({"error": "No valid cases in plan"})
                await session.commit()
                return

            # Execute with retry support
            all_cases = list(cases)
            start = time.perf_counter()
            passed = failed = broken = 0
            results: list[dict] = []
            _handlers: dict[int, ExecutionEventHandler] = {}

            for retry_attempt in range(plan.retry_count + 1):
                current_cases = all_cases if retry_attempt == 0 else [
                    c for c in all_cases
                    if any(
                        r["case_id"] == c["id"] and r["status"] in ("failed", "broken")
                        for r in results
                    )
                ]
                if not current_cases:
                    break

                try:
                    async for event in execute_plan(
                        execution_id, current_cases, env_vars, plan_vars=shared_plan_vars,
                        sinks=[allure_writer],
                    ):
                        if isinstance(event, StepStarted):
                            case_name = next(
                                (c["name"] for c in current_cases if c["id"] == event.case_id),
                                "",
                            )
                            # Create handler on first event for this case
                            handler = _get_or_create_handler(
                                event.case_id, execution_id, session, execution, case_name,
                                _handlers,
                            )
                            await handler.handle_step_started(event, event.case_id)
                        elif isinstance(event, StepCompleted):
                            handler = _handlers.get(event.case_id)
                            if handler:
                                await handler.handle_step_completed(event, event.case_id)
                        elif isinstance(event, CaseCompleted):
                            handler = _handlers.get(event.case_id)
                            case_name = next(
                                (c["name"] for c in current_cases if c["id"] == event.case_id),
                                "",
                            )
                            if handler is None:
                                handler = _get_or_create_handler(
                                    event.case_id, execution_id, session, execution, case_name,
                                    _handlers,
                                )
                            # Replace previous result for this case if retrying
                            results = [r for r in results if r["case_id"] != event.case_id]
                            results.append({
                                "case_id": event.case_id,
                                "case_name": case_name,
                                "status": event.status,
                                "duration_ms": event.duration_ms,
                                "summary": event.summary,
                                "steps": handler.steps,
                            })
                            execution.result_json = json.dumps(results)
                            await session.commit()
                except Exception as exc:
                    # Preserve collected results on failure
                    if results:
                        execution.status = "broken"
                        execution.result_json = json.dumps(results)
                    else:
                        execution.status = "broken"
                        execution.result_json = json.dumps({"error": str(exc)})
                    await session.commit()
                    return

            # Calculate final counts from last-attempt results
            for r in results:
                if r["status"] == "passed":
                    passed += 1
                elif r["status"] == "failed":
                    failed += 1
                elif r["status"] == "broken":
                    broken += 1

            elapsed = (time.perf_counter() - start) * 1000.0
            execution.status = "failed" if (failed or broken) else "passed"
            execution.passed_cases = passed
            execution.failed_cases = failed
            execution.broken_cases = broken
            execution.duration_ms = elapsed
            execution.result_json = json.dumps(results)
            await session.commit()

            # Send email notification if SMTP is configured
            try:
                from app.models.user import User
                from app.services.email_notifier import EmailNotifier

                notifier = EmailNotifier()
                if notifier.enabled:
                    # Get the triggering user's email
                    user_result = await session.execute(
                        select(User).where(User.id == execution.triggered_by)
                    )
                    user = user_result.scalar_one_or_none()
                    if user and user.email:
                        await notifier.send_execution_result(
                            to_email=user.email,
                            plan_name=plan.name,
                            execution_id=execution.id,
                            passed=passed,
                            total=execution.total_cases,
                            duration_ms=int(elapsed),
                        )
            except Exception:
                pass  # Notification failure must not fail the execution

        # Generate Allure HTML report after execution completes
        ReportService.generate(execution_id)
