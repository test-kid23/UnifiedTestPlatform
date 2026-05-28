from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.executor.common.events import StepCompleted, StepStarted
from app.executor.common.step_runner import StepRunner


class TestStepRunner:
    """Tests for the StepRunner class that executes mixed API/UI steps."""

    @pytest.mark.asyncio
    async def test_api_step_calls_http_executor_with_correct_params(self) -> None:
        """API step should call http_executor.execute with a correctly built RequestDef."""
        mock_http = MagicMock()
        mock_http.execute = AsyncMock(return_value={
            "status_code": 200,
            "headers": {"content-type": "application/json"},
            "body": {"result": "ok"},
            "elapsed_ms": 50.0,
            "request_method": "GET",
            "request_url": "http://example.com/api",
        })
        mock_browser = MagicMock()

        runner = StepRunner(http_executor=mock_http, browser_pool=mock_browser)
        steps = [
            {
                "type": "api",
                "request": {"method": "GET", "url": "http://example.com/api"},
            }
        ]

        events = [e async for e in runner.run_steps(steps)]

        mock_http.execute.assert_called_once()
        call_args = mock_http.execute.call_args
        request_def = call_args[0][0]
        assert request_def.method == "GET"
        assert request_def.url == "http://example.com/api"

        assert len(events) == 2
        step_started = events[0]
        assert isinstance(step_started, StepStarted)
        assert step_started.step_order == 1
        assert step_started.step_type == "api"
        step_completed = events[1]
        assert isinstance(step_completed, StepCompleted)
        assert step_completed.step_order == 1
        assert step_completed.status == "passed"

    @pytest.mark.asyncio
    async def test_ui_step_calls_ui_executor_with_correct_params(self) -> None:
        """UI step should call ui_executor.execute_step with the step dict and context."""
        mock_http = MagicMock()
        mock_browser = MagicMock()

        with patch("app.executor.common.step_runner.UiExecutor") as mock_ui_cls:
            mock_ui = mock_ui_cls.return_value
            mock_ui.execute_step = AsyncMock(return_value={
                "status": "passed",
                "message": "OK",
            })
            mock_ui.start_case = AsyncMock()
            mock_ui.finish_case = AsyncMock()

            runner = StepRunner(http_executor=mock_http, browser_pool=mock_browser)
            steps = [
                {"type": "ui", "action": "navigate", "url": "http://example.com"}
            ]

            events = [e async for e in runner.run_steps(steps)]

        mock_ui_cls.assert_called_once_with(mock_browser)
        mock_ui.start_case.assert_called_once()
        mock_ui.execute_step.assert_called_once()
        call_args = mock_ui.execute_step.call_args
        assert call_args[0][0]["action"] == "navigate"
        assert call_args[0][0]["url"] == "http://example.com"

        assert len(events) == 2
        step_started = events[0]
        assert isinstance(step_started, StepStarted)
        assert step_started.step_type == "ui"
        assert step_started.description == "navigate"
        step_completed = events[1]
        assert isinstance(step_completed, StepCompleted)
        assert step_completed.status == "passed"

    @pytest.mark.asyncio
    async def test_variable_extracted_from_api_available_in_next_step(self) -> None:
        """After an API step extracts a variable, it should be available to subsequent steps."""
        mock_http = MagicMock()
        mock_http.execute = AsyncMock(return_value={
            "status_code": 200,
            "headers": {},
            "body": {"token": "abc123"},
            "elapsed_ms": 50.0,
            "request_method": "POST",
            "request_url": "/login",
        })
        mock_browser = MagicMock()

        runner = StepRunner(http_executor=mock_http, browser_pool=mock_browser)

        steps = [
            {
                "type": "api",
                "request": {"method": "POST", "url": "/login"},
                "extract": [{"name": "token", "jsonpath": "$.token"}],
            },
        ]

        with patch("app.executor.common.step_runner.UiExecutor"):
            events = [e async for e in runner.run_steps(steps)]

        assert len(events) == 2
        step_completed = events[1]
        assert isinstance(step_completed, StepCompleted)
        assert step_completed.status == "passed"

        # Verify the extracted variable is in the context
        assert runner.context.resolve("${token}") == "abc123"

    @pytest.mark.asyncio
    async def test_step_failure_yields_step_completed_broken(self) -> None:
        """Network/connection errors yield StepCompleted with status='broken'.

        AssertionError (validation failures) yield status='failed',
        while unexpected exceptions like connection errors yield 'broken'.
        """
        mock_http = MagicMock()
        mock_http.execute = AsyncMock(side_effect=Exception("Connection refused"))
        mock_browser = MagicMock()

        runner = StepRunner(http_executor=mock_http, browser_pool=mock_browser)
        steps = [
            {"type": "api", "request": {"method": "GET", "url": "http://down.example.com"}},
        ]

        events = [e async for e in runner.run_steps(steps)]

        assert len(events) == 2
        assert isinstance(events[0], StepStarted)
        step_completed = events[1]
        assert isinstance(step_completed, StepCompleted)
        assert step_completed.status == "broken"
        assert "Connection refused" in step_completed.message

    @pytest.mark.asyncio
    async def test_assertion_failure_yields_step_completed_failed(self) -> None:
        """Validation/assertion failures yield StepCompleted with status='failed'."""
        mock_http = MagicMock()
        mock_http.execute = AsyncMock(side_effect=AssertionError("Values not equal"))
        mock_browser = MagicMock()

        runner = StepRunner(http_executor=mock_http, browser_pool=mock_browser)
        steps = [
            {"type": "api", "request": {"method": "GET", "url": "http://example.com"}},
        ]

        events = [e async for e in runner.run_steps(steps)]

        assert len(events) == 2
        step_completed = events[1]
        assert isinstance(step_completed, StepCompleted)
        assert step_completed.status == "failed"
        assert "Values not equal" in step_completed.message

    @pytest.mark.asyncio
    async def test_missing_action_raises_error(self) -> None:
        """UI step without 'action' key should raise ValueError."""
        mock_http = MagicMock()
        mock_browser = MagicMock()

        runner = StepRunner(http_executor=mock_http, browser_pool=mock_browser)
        steps = [{"type": "ui"}]  # missing "action"

        with pytest.raises(ValueError, match="action"):
            async for _ in runner.run_steps(steps):
                pass

    @pytest.mark.asyncio
    async def test_multiple_steps_in_sequence(self) -> None:
        """Multiple steps should execute in order with correct step_order numbering."""
        mock_http = MagicMock()
        mock_http.execute = AsyncMock(return_value={
            "status_code": 200,
            "headers": {},
            "body": {"result": "ok"},
            "elapsed_ms": 50.0,
            "request_method": "GET",
            "request_url": "/step",
        })
        mock_browser = MagicMock()

        runner = StepRunner(http_executor=mock_http, browser_pool=mock_browser)
        steps = [
            {"type": "api", "request": {"method": "GET", "url": "/step1"}},
            {"type": "api", "request": {"method": "POST", "url": "/step2"}},
            {"type": "api", "request": {"method": "GET", "url": "/step3"}},
        ]

        events = [e async for e in runner.run_steps(steps)]

        assert len(events) == 6
        assert mock_http.execute.call_count == 3

        # Check step_order increments
        started_events = [e for e in events if isinstance(e, StepStarted)]
        assert started_events[0].step_order == 1
        assert started_events[1].step_order == 2
        assert started_events[2].step_order == 3

        completed_events = [e for e in events if isinstance(e, StepCompleted)]
        assert completed_events[0].step_order == 1
        assert completed_events[1].step_order == 2
        assert completed_events[2].step_order == 3

    @pytest.mark.asyncio
    async def test_unknown_step_type_raises_error(self) -> None:
        """A step with an unknown type should raise ValueError."""
        mock_http = MagicMock()
        mock_browser = MagicMock()

        runner = StepRunner(http_executor=mock_http, browser_pool=mock_browser)
        steps = [{"type": "database", "query": "SELECT 1"}]

        with pytest.raises(ValueError, match="Unknown step type"):
            async for _ in runner.run_steps(steps):
                pass

    @pytest.mark.asyncio
    async def test_api_step_missing_request_raises_error(self) -> None:
        """API step without 'request' key should raise ValueError."""
        mock_http = MagicMock()
        mock_browser = MagicMock()

        runner = StepRunner(http_executor=mock_http, browser_pool=mock_browser)
        steps = [{"type": "api"}]

        with pytest.raises(ValueError, match="request"):
            async for _ in runner.run_steps(steps):
                pass
