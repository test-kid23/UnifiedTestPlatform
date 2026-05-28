from __future__ import annotations

import contextlib
import time
from collections.abc import AsyncIterator
from typing import Any, Literal

from app.executor.api.http_executor import HttpExecutor
from app.executor.common.event_sink import EventSink
from app.executor.common.events import (
    CaseCompleted,
    CaseStarted,
    ExecutionEvent,
    StepCompleted,
    StepStarted,
)
from app.executor.common.step_runner import StepRunner
from app.executor.ui.browser_pool import BrowserPool


async def execute_plan(
    execution_id: int,
    cases: list[dict[str, Any]],
    env_vars: dict[str, Any],
    config: dict[str, Any] | None = None,
    sinks: list[EventSink] | None = None,
    plan_vars: dict[str, Any] | None = None,
) -> AsyncIterator[ExecutionEvent]:
    """Execute a test plan, yielding events for each step/case.

    Platform calls:
        async for event in execute_plan(...):
            # write to DB, push websocket, write allure

    sinks: Optional list of EventSink adapters notified at lifecycle points.
    """
    http_executor = HttpExecutor()
    has_ui = any(
        c.get("type") in ("ui", "mixed")
        or any(s.get("type") == "ui" for s in (c.get("steps") or []))
        for c in cases
    )
    browser_pool = BrowserPool() if has_ui else None
    runner = StepRunner(http_executor=http_executor, browser_pool=browser_pool)
    runner.context.env_vars = env_vars
    runner.context.plan_vars = dict(plan_vars) if plan_vars else {}

    async def _notify(fn_name: str, event: ExecutionEvent) -> None:
        if sinks:
            for sink in sinks:
                with contextlib.suppress(Exception):
                    await getattr(sink, fn_name)(event)

    try:
        if browser_pool:
            await browser_pool.start()
        for case in cases:
            case_id = case.get("id", 0)
            name = case.get("name", "")
            steps = case.get("steps", [])
            variables = case.get("variables", {})

            runner.context.case_vars = dict(variables)
            runner.context.step_vars = {}

            start = time.perf_counter()

            case_started = CaseStarted(
                execution_id=execution_id,
                case_id=case_id,
                name=name,
                total_steps=len(steps),
            )
            yield case_started
            await _notify("on_case_started", case_started)

            step_results: list[ExecutionEvent] = []
            async for event in runner.run_steps(steps):
                event.execution_id = execution_id
                event.case_id = case_id
                step_results.append(event)
                yield event
                if isinstance(event, StepStarted):
                    await _notify("on_step_started", event)
                elif isinstance(event, StepCompleted):
                    await _notify("on_step_completed", event)

            await runner.finish_case()

            elapsed = (time.perf_counter() - start) * 1000.0

            completed = [e for e in step_results if isinstance(e, StepCompleted)]
            has_failed = any(e.status == "failed" for e in completed)
            has_broken = any(e.status == "broken" for e in completed)

            # Collect extracted vars from all steps for plan-level sharing
            all_extractions: dict[str, object] = {}
            for e in completed:
                if e.extractions:
                    for k, v in e.extractions.items():
                        all_extractions[k] = v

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

            case_completed = CaseCompleted(
                execution_id=execution_id,
                case_id=case_id,
                status=status,
                duration_ms=elapsed,
                summary=summary,
                extracted_vars=all_extractions,
            )
            yield case_completed
            await _notify("on_case_completed", case_completed)
    finally:
        if browser_pool:
            await browser_pool.stop()
        await http_executor.close()
