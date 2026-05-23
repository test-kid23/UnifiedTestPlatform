from __future__ import annotations

import time
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Literal

from app.executor.api.http_executor import HttpExecutor
from app.executor.common.step_runner import StepRunner
from app.executor.ui.browser_pool import BrowserPool


@dataclass
class ExecutionEvent:
    """Base event for execution stream."""

    execution_id: int
    case_id: int = 0
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))  # noqa: UP017


@dataclass
class CaseStarted(ExecutionEvent):
    """Emitted when a test case begins execution."""

    case_id: int = 0
    name: str = ""
    total_steps: int = 0


@dataclass
class StepStarted(ExecutionEvent):
    """Emitted when a step begins execution."""

    case_id: int = 0
    step_order: int = 0
    step_type: Literal["api", "ui"] = "api"
    description: str = ""


@dataclass
class StepCompleted(ExecutionEvent):
    """Emitted when a step completes (pass, fail, broken, or skipped)."""

    case_id: int = 0
    step_order: int = 0
    status: Literal["passed", "failed", "broken", "skipped"] = "passed"
    duration_ms: float = 0.0
    message: str = ""
    screenshot_path: str | None = None


@dataclass
class CaseCompleted(ExecutionEvent):
    """Emitted when a test case finishes execution."""

    case_id: int = 0
    status: Literal["passed", "failed", "broken"] = "passed"
    duration_ms: float = 0.0
    summary: dict[str, int] = field(default_factory=dict)


async def execute_plan(
    execution_id: int,
    cases: list[dict[str, Any]],
    env_vars: dict[str, Any],
    config: dict[str, Any] | None = None,
) -> AsyncIterator[ExecutionEvent]:
    """Execute a test plan, yielding events for each step/case.

    Platform calls:
        async for event in execute_plan(...):
            # write to DB, push websocket, write allure
    """
    http_executor = HttpExecutor()
    browser_pool = BrowserPool()
    runner = StepRunner(http_executor=http_executor, browser_pool=browser_pool)
    runner.context.env_vars = env_vars

    try:
        for case in cases:
            case_id = case.get("id", 0)
            name = case.get("name", "")
            steps = case.get("steps", [])
            variables = case.get("variables", {})

            # Reset case/step scope for each case
            runner.context.case_vars = dict(variables)
            runner.context.step_vars = {}

            start = time.perf_counter()

            yield CaseStarted(
                execution_id=execution_id,
                case_id=case_id,
                name=name,
                total_steps=len(steps),
            )

            step_results: list[ExecutionEvent] = []
            async for event in runner.run_steps(steps):
                event.execution_id = execution_id
                event.case_id = case_id
                step_results.append(event)
                yield event

            elapsed = (time.perf_counter() - start) * 1000.0

            completed = [e for e in step_results if isinstance(e, StepCompleted)]
            has_failed = any(e.status == "failed" for e in completed)
            has_broken = any(e.status == "broken" for e in completed)

            if has_broken:
                status: Literal["passed", "failed", "broken"] = "broken"
            elif has_failed:
                status = "failed"
            else:
                status = "passed"

            summary = {
                "total": len(steps),
                "passed": sum(1 for e in completed if e.status == "passed"),
                "failed": sum(1 for e in completed if e.status == "failed"),
                "broken": sum(1 for e in completed if e.status == "broken"),
            }

            yield CaseCompleted(
                execution_id=execution_id,
                case_id=case_id,
                status=status,
                duration_ms=elapsed,
                summary=summary,
            )
    finally:
        await http_executor.close()
