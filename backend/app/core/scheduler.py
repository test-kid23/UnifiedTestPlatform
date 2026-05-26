"""Background cron scheduler for test plans.

Runs as an asyncio task within the FastAPI lifespan.
Checks active cron plans every 30 seconds and triggers executions.
"""

from __future__ import annotations

import asyncio
import contextlib
from datetime import UTC, datetime

from sqlalchemy import select

from app.core.db import AsyncSessionLocal
from app.core.logging import get_logger
from app.models.test_plan import TestPlan
from app.services.plan_service import PlanService

logger = get_logger(__name__)


class CronScheduler:
    """Simple cron-like scheduler that polls for due plans."""

    def __init__(self) -> None:
        self._task: asyncio.Task | None = None
        self._running = False

    async def start(self) -> None:
        """Start the scheduler background task."""
        self._running = True
        self._task = asyncio.create_task(self._loop())
        logger.info("Cron scheduler started")

    async def stop(self) -> None:
        """Stop the scheduler."""
        self._running = False
        if self._task:
            self._task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._task
        logger.info("Cron scheduler stopped")

    async def _loop(self) -> None:
        """Main loop: checks for due plans every 60 seconds."""
        while self._running:
            try:
                await self._tick()
            except Exception:
                logger.exception("Cron scheduler tick error")
            await asyncio.sleep(60)

    async def _tick(self) -> None:
        """Check all plans with cron expressions and trigger if due."""
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(TestPlan).where(TestPlan.cron_expression.isnot(None))
            )
            plans = list(result.scalars().all())

            now = datetime.now(UTC)
            for plan in plans:
                if plan.cron_expression and _is_due(plan.cron_expression, now):
                    await _trigger_plan(plan)


async def _trigger_plan(plan: TestPlan) -> None:
    """Create execution and run in background."""
    async with AsyncSessionLocal() as session:
        from app.models.execution import Execution
        execution = Execution(
            project_id=plan.project_id,
            plan_id=plan.id,
            status="pending",
            total_cases=len(plan.case_ids),
            triggered_by=plan.created_by,
            trigger_type="cron",
        )
        session.add(execution)
        await session.commit()
        await session.refresh(execution)
        exec_id = execution.id

    svc = PlanService(session)
    task = asyncio.create_task(_run(svc, exec_id, plan.id))
    # Keep reference to prevent GC
    _ = task


async def _run(svc: PlanService, execution_id: int, plan_id: int) -> None:
    try:
        await svc.run_execution(execution_id, plan_id)
    except Exception:
        logger.exception("Cron execution failed for plan %s", plan_id)


_CRON_FIELD_COUNT = 5


def _is_due(cron_expr: str, now: datetime) -> bool:
    """Simple cron check — only supports 'every N minutes' and fixed times."""
    try:
        parts = cron_expr.strip().split()
        if len(parts) != _CRON_FIELD_COUNT:
            return False

        minute, hour, day, month, weekday = parts

        # Every N minutes: */5 * * * *
        if minute.startswith("*/") and hour == "*" and day == "*":
            interval = int(minute[2:])
            return now.minute % interval == 0

        # Simple fixed time: M H * * *
        if minute.isdigit() and hour.isdigit():
            return now.minute == int(minute) and now.hour == int(hour)
    except (ValueError, IndexError):
        return False

    return False
