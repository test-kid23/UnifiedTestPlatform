"""E2E test: StepRunner with mixed scenarios — API + UI step orchestration.

Exercises the StepRunner directly with mocked backends to verify
event ordering, variable passing, and mixed-scenario sequencing.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.executor.common.events import StepCompleted, StepStarted
from app.executor.common.step_runner import StepRunner


class TestE2EStepRunner:
    """E2E tests that exercise StepRunner with mocked HttpExecutor and BrowserPool."""

    @pytest.mark.asyncio
    async def test_step_runner_api_steps_execute_in_order(self) -> None:
        """Run 2 API steps → verify both execute in order with correct event sequence."""
        mock_http = MagicMock()
        mock_http.execute = AsyncMock(return_value={
            "status_code": 200,
            "headers": {"content-type": "application/json"},
            "body": {"result": "ok"},
            "elapsed_ms": 45.0,
            "request_method": "GET",
            "request_url": "/api/step",
        })
        mock_browser = MagicMock()

        runner = StepRunner(http_executor=mock_http, browser_pool=mock_browser)
        steps: list[dict[str, object]] = [
            {"type": "api", "request": {"method": "GET", "url": "/api/first"}},
            {
                "type": "api",
                "request": {
                    "method": "POST",
                    "url": "/api/second",
                    "json": {"key": "val"},
                },
            },
        ]

        events = [e async for e in runner.run_steps(steps)]

        # 4 events: 2 StepStarted + 2 StepCompleted
        assert len(events) == 4

        started = [e for e in events if isinstance(e, StepStarted)]
        completed = [e for e in events if isinstance(e, StepCompleted)]
        assert len(started) == 2
        assert len(completed) == 2

        # Verify interleaved order: start-1, complete-1, start-2, complete-2
        assert isinstance(events[0], StepStarted)
        assert events[0].step_order == 1
        assert isinstance(events[1], StepCompleted)
        assert events[1].step_order == 1
        assert isinstance(events[2], StepStarted)
        assert events[2].step_order == 2
        assert isinstance(events[3], StepCompleted)
        assert events[3].step_order == 2

        # Verify both passed
        assert all(c.status == "passed" for c in completed)
        assert mock_http.execute.call_count == 2

    @pytest.mark.asyncio
    async def test_step_runner_variable_passing_between_steps(self) -> None:
        """API step extracts token → next API step uses ${token} in headers.

        The second step's RequestDef contains the variable reference, and the
        context has the resolved value (resolution happens in RequestBuilder during HTTP execution).
        """
        mock_http = MagicMock()
        mock_http.execute = AsyncMock(return_value={
            "status_code": 200,
            "headers": {},
            "body": {"data": {"token": "jwt-secret-xyz"}},
            "elapsed_ms": 50.0,
            "request_method": "POST",
            "request_url": "/login",
        })
        mock_browser = MagicMock()

        runner = StepRunner(http_executor=mock_http, browser_pool=mock_browser)
        steps: list[dict[str, object]] = [
            {
                "type": "api",
                "request": {"method": "POST", "url": "/login", "json": {"user": "admin"}},
                "extract": [{"name": "token", "jsonpath": "$.data.token"}],
            },
            {
                "type": "api",
                "request": {
                    "method": "GET",
                    "url": "/api/profile",
                    "headers": {"Authorization": "Bearer ${token}"},
                },
            },
        ]

        events = [e async for e in runner.run_steps(steps)]

        assert len(events) == 4
        assert mock_http.execute.call_count == 2

        # Verify extracted token is in context
        assert runner.context.resolve("${token}") == "jwt-secret-xyz"

        # Verify the second step's RequestDef contains the unresolved variable reference
        # (resolution happens later in RequestBuilder, which is tested in request_builder tests)
        second_call_args = mock_http.execute.call_args_list[1][0]
        second_request_def = second_call_args[0]
        assert second_request_def.headers == {"Authorization": "Bearer ${token}"}

        # Both steps should pass
        completed = [e for e in events if isinstance(e, StepCompleted)]
        assert all(c.status == "passed" for c in completed)

    @pytest.mark.asyncio
    async def test_step_runner_mixed_api_ui_api(self) -> None:
        """API → UI → API: verify correct step ordering and event types."""
        mock_http = MagicMock()
        mock_http.execute = AsyncMock(return_value={
            "status_code": 200,
            "headers": {},
            "body": {"ok": True},
            "elapsed_ms": 30.0,
            "request_method": "GET",
            "request_url": "/api/data",
        })
        mock_browser = MagicMock()

        with patch("app.executor.common.step_runner.UiExecutor") as mock_ui_cls:
            mock_ui = mock_ui_cls.return_value
            mock_ui.execute_step = AsyncMock(return_value={
                "status": "passed",
                "message": "UI step OK",
            })
            mock_ui.start_case = AsyncMock()

            runner = StepRunner(http_executor=mock_http, browser_pool=mock_browser)
            steps: list[dict[str, object]] = [
                {"type": "api", "request": {"method": "GET", "url": "/api/pre-check"}},
                {"type": "ui", "action": "navigate", "url": "/dashboard"},
                {"type": "api", "request": {"method": "POST", "url": "/api/confirm"}},
            ]

            events = [e async for e in runner.run_steps(steps)]

        started = [e for e in events if isinstance(e, StepStarted)]
        completed = [e for e in events if isinstance(e, StepCompleted)]

        assert len(started) == 3
        assert len(completed) == 3
        assert len(events) == 6

        # Verify step ordering
        assert started[0].step_order == 1
        assert started[1].step_order == 2
        assert started[2].step_order == 3

        # Verify step types
        assert started[0].step_type == "api"
        assert started[1].step_type == "ui"
        assert started[2].step_type == "api"

        # Verify all passed
        assert all(c.status == "passed" for c in completed)

        # Verify UI executor was initialized once and used
        mock_ui_cls.assert_called_once_with(mock_browser)
        mock_ui.start_case.assert_called_once()
        assert mock_http.execute.call_count == 2  # only API steps
        assert mock_ui.execute_step.call_count == 1  # only UI step

    @pytest.mark.asyncio
    async def test_step_runner_missing_step_type_raises(self) -> None:
        """Step without a 'type' field should raise ValueError."""
        runner = StepRunner(http_executor=MagicMock(), browser_pool=MagicMock())
        steps: list[dict[str, object]] = [{"action": "click"}]  # no type

        with pytest.raises(ValueError, match="type"):
            async for _ in runner.run_steps(steps):
                pass

    @pytest.mark.asyncio
    async def test_step_runner_unknown_step_type_raises(self) -> None:
        """Step with unknown type should raise ValueError."""
        runner = StepRunner(http_executor=MagicMock(), browser_pool=MagicMock())
        steps: list[dict[str, object]] = [{"type": "grpc", "service": "X"}]

        with pytest.raises(ValueError, match="Unknown step type"):
            async for _ in runner.run_steps(steps):
                pass
