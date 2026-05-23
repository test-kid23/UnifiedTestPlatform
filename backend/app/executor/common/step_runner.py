from __future__ import annotations

import time
from collections.abc import AsyncIterator
from typing import TYPE_CHECKING, Any

from app.executor.api.extractors import ResponseExtractor
from app.executor.common.context import ExecutionContext
from app.executor.common.loader import RequestDef
from app.executor.ui.ui_executor import UiExecutor

if TYPE_CHECKING:
    from app.executor.common.engine import ExecutionEvent


class StepRunner:
    """Execute mixed scenario steps (api + ui) sequentially, sharing ExecutionContext.

    API steps use HttpExecutor; UI steps use UiExecutor backed by BrowserPool.
    Variables extracted from API responses are available to subsequent steps.
    """

    def __init__(
        self, http_executor: Any, browser_pool: Any
    ) -> None:
        self.http = http_executor
        self.browser = browser_pool
        self.context = ExecutionContext()
        self._ui_executor: UiExecutor | None = None

    async def run_steps(self, steps: list[dict[str, Any]]) -> AsyncIterator[ExecutionEvent]:
        """Execute steps sequentially, yielding StepStarted/StepCompleted events.

        Raises ValueError for invalid step definitions (missing type/action/request).
        """
        # Lazy import to avoid circular dependency with engine.py
        from app.executor.common.engine import StepCompleted, StepStarted  # noqa: PLC0415

        for i, step in enumerate(steps):
            step_order = i + 1
            step_type = step.get("type", "")

            if not step_type:
                raise ValueError("Step missing required 'type' field")
            if step_type not in ("api", "ui"):
                raise ValueError(f"Unknown step type: {step_type!r}")

            if step_type == "api":
                async for event in self._run_api_step(step, step_order, StepStarted, StepCompleted):
                    yield event
            elif step_type == "ui":
                async for event in self._run_ui_step(step, step_order, StepStarted, StepCompleted):
                    yield event

    async def _run_api_step(
        self,
        step: dict[str, Any],
        step_order: int,
        step_started_cls: type,
        step_completed_cls: type,
    ) -> AsyncIterator[Any]:
        """Execute a single API step."""
        request_raw = step.get("request")
        if not request_raw:
            raise ValueError("API step missing required 'request' field")

        request_def = RequestDef(
            method=str(request_raw.get("method", "GET")).upper(),
            url=str(request_raw.get("url", "")),
            headers=dict(request_raw.get("headers", {})),
            json=request_raw.get("json"),
            params=request_raw.get("params"),
            data=request_raw.get("data"),
        )

        description = f"{request_def.method} {request_def.url}"

        yield step_started_cls(
            execution_id=0,
            case_id=0,
            step_order=step_order,
            step_type="api",
            description=description,
        )

        start = time.perf_counter()
        try:
            response = await self.http.execute(request_def, self.context)
            elapsed = (time.perf_counter() - start) * 1000.0

            # Run extractors and set variables in context
            extract_rules = step.get("extract", [])
            if extract_rules:
                extracted = ResponseExtractor.extract(response, extract_rules)
                for name, value in extracted.items():
                    self.context.set_step(name, value)

            yield step_completed_cls(
                execution_id=0,
                case_id=0,
                step_order=step_order,
                status="passed",
                duration_ms=elapsed,
                message=f"{response['status_code']} OK",
            )
        except Exception as exc:
            elapsed = (time.perf_counter() - start) * 1000.0
            yield step_completed_cls(
                execution_id=0,
                case_id=0,
                step_order=step_order,
                status="failed",
                duration_ms=elapsed,
                message=str(exc),
            )

    async def _run_ui_step(
        self,
        step: dict[str, Any],
        step_order: int,
        step_started_cls: type,
        step_completed_cls: type,
    ) -> AsyncIterator[Any]:
        """Execute a single UI step."""
        action = step.get("action", "")
        if not action:
            raise ValueError("UI step missing required 'action' field")

        if self._ui_executor is None:
            self._ui_executor = UiExecutor(self.browser)
            await self._ui_executor.start_case()

        yield step_started_cls(
            execution_id=0,
            case_id=0,
            step_order=step_order,
            step_type="ui",
            description=str(action),
        )

        start = time.perf_counter()
        try:
            result = await self._ui_executor.execute_step(step, self.context)
            elapsed = (time.perf_counter() - start) * 1000.0
            msg = str(result.get("message", "OK"))
            raw_status = str(result.get("status", "passed"))

            status = "passed"
            if raw_status == "failed":
                status = "failed"

            yield step_completed_cls(
                execution_id=0,
                case_id=0,
                step_order=step_order,
                status=status,
                duration_ms=elapsed,
                message=msg,
            )
        except Exception as exc:
            elapsed = (time.perf_counter() - start) * 1000.0
            yield step_completed_cls(
                execution_id=0,
                case_id=0,
                step_order=step_order,
                status="failed",
                duration_ms=elapsed,
                message=str(exc),
            )
