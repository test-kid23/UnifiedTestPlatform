from __future__ import annotations

import contextlib
import time
import traceback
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


def _format_browser_error(exc: Exception) -> str:
    """Build a user-friendly error message for browser startup failures.

    Detects common Playwright/Chromium startup issues and provides
    actionable hints alongside the raw error message.
    """
    msg = str(exc)
    hints: list[str] = []

    if "executable doesn't exist" in msg or "Executable doesn't exist" in msg:
        hints.append(
            "Chromium 浏览器未安装。请在服务器上运行: playwright install chromium"
        )
    if "libgbm" in msg or "libgbm.so" in msg:
        hints.append(
            "缺少系统依赖 libgbm。请在 Dockerfile 中添加 libgbm1，"
            "或在宿主机上安装: apt-get install -y libgbm1"
        )
    if "Target closed" in msg:
        hints.append(
            "浏览器进程意外退出。可能原因是缺少系统依赖库（如 libnss3, libx11-xcb1 等），"
            "或内存不足导致浏览器被 OOM Killer 终止。"
        )
    if "connect ECONNREFUSED" in msg or "Protocol error" in msg:
        hints.append(
            "无法连接到浏览器进程。确认 Playwright 已安装且浏览器版本与驱动匹配: "
            "playwright install --force chromium"
        )

    if hints:
        return f"{msg}\n可能原因: {'; '.join(hints)}"
    return msg


def _format_exception_chain(exc: Exception) -> str:
    """Build a detailed error message including traceback and cause chain.

    Includes the full traceback and walks the __cause__ chain to surface
    root causes like SSL errors, connection refused, DNS failures, etc.
    """
    parts: list[str] = []

    # 添加完整 traceback
    tb_lines = traceback.format_exception(type(exc), exc, exc.__traceback__)
    parts.append("".join(tb_lines).strip())

    # 遍历 __cause__ 链，补充根因信息
    seen: set[tuple[str, str]] = set()
    current: BaseException | None = exc.__cause__
    while current is not None:
        cls_name = type(current).__name__
        cause_msg = str(current)
        key = (cls_name, cause_msg)
        if key not in seen:
            seen.add(key)
            if cause_msg:
                parts.append(f"Caused by: {cls_name}: {cause_msg}")
            else:
                parts.append(f"Caused by: {cls_name}")
        current = current.__cause__

    return "\n".join(parts)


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

    import structlog

    logger = structlog.get_logger(__name__)

    # 启动浏览器（如有 UI 步骤）
    if browser_pool:
        try:
            await browser_pool.start()
        except Exception as exc:
            # 浏览器启动失败：生成 broken 的 CaseCompleted 事件，不再继续执行
            logger.error(
                "BrowserPool.start() failed, all UI cases will be broken",
                execution_id=execution_id,
                exc_info=True,
            )
            for case in cases:
                case_id = case.get("id", 0)
                steps = case.get("steps", [])
                broken_completed = CaseCompleted(
                    execution_id=execution_id,
                    case_id=case_id,
                    status="broken",
                    duration_ms=0.0,
                    summary={
                        "total": len(steps),
                        "passed": 0,
                        "failed": 0,
                        "broken": len(steps),
                        "error": _format_browser_error(exc),
                    },
                    extracted_vars={},
                )
                yield broken_completed
                await _notify("on_case_completed", broken_completed)
            return  # 浏览器失败后直接返回，finally 块会执行 cleanup

    try:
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
            try:
                async for event in runner.run_steps(steps):
                    event.execution_id = execution_id
                    event.case_id = case_id
                    step_results.append(event)
                    yield event
                    if isinstance(event, StepStarted):
                        await _notify("on_step_started", event)
                    elif isinstance(event, StepCompleted):
                        await _notify("on_step_completed", event)
            except Exception as exc:
                # Per-case 异常捕获：run_steps 内部未处理的异常（如 run_steps 本身的结构性错误）
                # 仍能生成 CaseCompleted(broken)，不影响同批次其他 case
                logger.error(
                    "Case execution aborted by unhandled exception",
                    execution_id=execution_id,
                    case_id=case_id,
                    case_name=name,
                    exc_info=True,
                )
                # 为剩余步骤生成 broken 的 StepCompleted 事件
                last_order = max(
                    (e.step_order for e in step_results if isinstance(e, StepCompleted)),
                    default=0,
                )
                for i in range(last_order + 1, len(steps) + 1):
                    broken_step = StepCompleted(
                        execution_id=execution_id,
                        case_id=case_id,
                        step_order=i,
                        step_type="ui",
                        status="broken",
                        duration_ms=0.0,
                        message=f"Case aborted: {_format_exception_chain(exc)}",
                    )
                    step_results.append(broken_step)
                    yield broken_step
                    await _notify("on_step_completed", broken_step)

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
