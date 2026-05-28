from __future__ import annotations

from collections.abc import AsyncIterator
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.executor.common.engine import execute_plan
from app.executor.common.events import (
    CaseCompleted,
    CaseStarted,
    ExecutionEvent,
    StepCompleted,
    StepStarted,
)


async def _event_stream(*events: ExecutionEvent) -> AsyncIterator[ExecutionEvent]:
    """Helper to create an async generator from a sequence of events."""
    for event in events:
        yield event


class TestEventDataclasses:
    """Tests for the ExecutionEvent dataclass hierarchy."""

    def test_case_started_creation(self) -> None:
        event = CaseStarted(
            execution_id=1,
            case_id=42,
            name="Login Test",
            total_steps=3,
        )
        assert event.execution_id == 1
        assert event.case_id == 42
        assert event.name == "Login Test"
        assert event.total_steps == 3
        assert event.timestamp is not None

    def test_step_started_creation(self) -> None:
        event = StepStarted(
            execution_id=1,
            case_id=42,
            step_order=1,
            step_type="api",
            description="POST /login",
        )
        assert event.execution_id == 1
        assert event.case_id == 42
        assert event.step_order == 1
        assert event.step_type == "api"
        assert event.description == "POST /login"

    def test_step_completed_passed_creation(self) -> None:
        event = StepCompleted(
            execution_id=1,
            case_id=42,
            step_order=1,
            status="passed",
            duration_ms=150.0,
            message="200 OK",
        )
        assert event.execution_id == 1
        assert event.case_id == 42
        assert event.step_order == 1
        assert event.status == "passed"
        assert event.duration_ms == 150.0
        assert event.message == "200 OK"
        assert event.screenshot_path is None

    def test_step_completed_failed_with_screenshot(self) -> None:
        event = StepCompleted(
            execution_id=1,
            case_id=42,
            step_order=2,
            status="failed",
            duration_ms=300.0,
            message="Element not found",
            screenshot_path="/tmp/screenshots/step_2.png",
        )
        assert event.status == "failed"
        assert event.screenshot_path == "/tmp/screenshots/step_2.png"

    def test_case_completed_creation(self) -> None:
        event = CaseCompleted(
            execution_id=1,
            case_id=42,
            status="passed",
            duration_ms=500.0,
            summary={"total": 3, "passed": 3, "failed": 0},
        )
        assert event.execution_id == 1
        assert event.case_id == 42
        assert event.status == "passed"
        assert event.duration_ms == 500.0
        assert event.summary == {"total": 3, "passed": 3, "failed": 0}

    def test_execution_event_base_fields(self) -> None:
        event = ExecutionEvent(execution_id=1)
        assert event.execution_id == 1
        assert event.timestamp is not None


class TestExecutePlan:
    """Tests for the execute_plan async generator."""

    @pytest.mark.asyncio
    async def test_yields_case_started_event(self) -> None:
        """execute_plan yields CaseStarted for a single case."""
        cases = [
            {
                "id": 1,
                "name": "Test Case",
                "type": "api",
                "steps": [
                    {"type": "api", "request": {"method": "GET", "url": "http://example.com"}}
                ],
            }
        ]

        with (
            patch("app.executor.common.engine.StepRunner") as mock_cls,
            patch("app.executor.common.engine.BrowserPool") as mock_pool_cls,
        ):
            mock_runner = mock_cls.return_value
            mock_runner.run_steps.return_value = _event_stream()
            mock_runner.context = MagicMock()
            mock_runner.finish_case = AsyncMock()
            mock_pool = mock_pool_cls.return_value
            mock_pool.start = AsyncMock()
            mock_pool.stop = AsyncMock()

            events = [e async for e in execute_plan(1, cases, {})]

        assert len(events) >= 1
        first = events[0]
        assert isinstance(first, CaseStarted)
        assert first.execution_id == 1
        assert first.case_id == 1
        assert first.name == "Test Case"
        assert first.total_steps == 1

    @pytest.mark.asyncio
    async def test_empty_cases_yields_nothing(self) -> None:
        """execute_plan with an empty cases list yields no events."""
        with patch("app.executor.common.engine.BrowserPool") as mock_pool_cls:
            mock_pool = mock_pool_cls.return_value
            mock_pool.start = AsyncMock()
            mock_pool.stop = AsyncMock()
            events = [e async for e in execute_plan(1, [], {})]
        assert len(events) == 0

    @pytest.mark.asyncio
    async def test_browser_pool_not_started_for_api_only_cases(self) -> None:
        """BrowserPool must NOT be created when all cases are API-only."""
        cases = [
            {
                "id": 1,
                "name": "Login",
                "type": "api",
                "steps": [
                    {"type": "api", "request": {"method": "POST", "url": "/login"}}
                ],
            }
        ]

        with (
            patch("app.executor.common.engine.StepRunner") as mock_runner_cls,
            patch("app.executor.common.engine.BrowserPool") as mock_pool_cls,
        ):
            mock_runner = mock_runner_cls.return_value
            mock_runner.run_steps.return_value = _event_stream()
            mock_runner.context = MagicMock()
            mock_runner.finish_case = AsyncMock()

            mock_pool = mock_pool_cls.return_value
            mock_pool.start = AsyncMock()
            mock_pool.stop = AsyncMock()

            events = [e async for e in execute_plan(1, cases, {})]

            # BrowserPool must NOT be created for API-only cases
            mock_pool.start.assert_not_called()
            mock_pool.stop.assert_not_called()

        assert len(events) >= 2  # CaseStarted + CaseCompleted

    @pytest.mark.asyncio
    async def test_browser_pool_started_for_ui_cases(self) -> None:
        """BrowserPool must be started when cases include UI steps."""
        cases = [
            {
                "id": 1,
                "name": "UI Test",
                "type": "ui",
                "steps": [
                    {"type": "ui", "action": "navigate", "url": "/login"}
                ],
            }
        ]

        with (
            patch("app.executor.common.engine.StepRunner") as mock_runner_cls,
            patch("app.executor.common.engine.BrowserPool") as mock_pool_cls,
        ):
            mock_runner = mock_runner_cls.return_value
            mock_runner.run_steps.return_value = _event_stream()
            mock_runner.context = MagicMock()
            mock_runner.finish_case = AsyncMock()

            mock_pool = mock_pool_cls.return_value
            mock_pool.start = AsyncMock()
            mock_pool.stop = AsyncMock()

            events = [e async for e in execute_plan(1, cases, {})]

            mock_pool.start.assert_called_once()
            mock_pool.stop.assert_called_once()

        assert len(events) >= 2

    @pytest.mark.asyncio
    async def test_finish_case_called_between_cases(self) -> None:
        """Engine must call runner.finish_case() after each case's steps complete."""
        cases = [
            {
                "id": 1,
                "name": "Case 1",
                "type": "api",
                "steps": [{"type": "api", "request": {"method": "GET", "url": "/1"}}],
            },
            {
                "id": 2,
                "name": "Case 2",
                "type": "api",
                "steps": [{"type": "api", "request": {"method": "GET", "url": "/2"}}],
            },
        ]

        with (
            patch("app.executor.common.engine.StepRunner") as mock_runner_cls,
            patch("app.executor.common.engine.BrowserPool") as mock_pool_cls,
        ):
            mock_runner = mock_runner_cls.return_value
            mock_runner.run_steps.return_value = _event_stream()
            mock_runner.context = MagicMock()
            mock_runner.finish_case = AsyncMock()
            mock_pool = mock_pool_cls.return_value
            mock_pool.start = AsyncMock()
            mock_pool.stop = AsyncMock()

            events = [e async for e in execute_plan(1, cases, {})]

            # finish_case must be called once per case
            assert mock_runner.finish_case.call_count == 2

        assert len(events) >= 4  # 2 × (CaseStarted + CaseCompleted)

    @pytest.mark.asyncio
    async def test_one_api_case_full_lifecycle(self) -> None:
        """execute_plan yields CaseStarted -> StepStarted -> StepCompleted -> CaseCompleted."""
        cases = [
            {
                "id": 1,
                "name": "Login",
                "type": "api",
                "steps": [
                    {"type": "api", "request": {"method": "POST", "url": "/login"}}
                ],
            }
        ]

        step_started = StepStarted(
            execution_id=0, case_id=0, step_order=1,
            step_type="api", description="POST /login",
        )
        step_completed = StepCompleted(
            execution_id=0, case_id=0, step_order=1,
            status="passed", duration_ms=100.0, message="200 OK",
        )

        with (
            patch("app.executor.common.engine.StepRunner") as mock_cls,
            patch("app.executor.common.engine.BrowserPool") as mock_pool_cls,
        ):
            mock_runner = mock_cls.return_value
            mock_runner.run_steps.return_value = _event_stream(step_started, step_completed)
            mock_runner.context = MagicMock()
            mock_runner.finish_case = AsyncMock()
            mock_pool = mock_pool_cls.return_value
            mock_pool.start = AsyncMock()
            mock_pool.stop = AsyncMock()

            events = [e async for e in execute_plan(1, cases, {})]

        assert len(events) == 4

        assert isinstance(events[0], CaseStarted)
        assert events[0].case_id == 1
        assert events[0].name == "Login"
        assert events[0].total_steps == 1

        assert isinstance(events[1], StepStarted)
        assert events[1].execution_id == 1
        assert events[1].case_id == 1

        assert isinstance(events[2], StepCompleted)
        assert events[2].status == "passed"

        assert isinstance(events[3], CaseCompleted)
        assert events[3].case_id == 1
        assert events[3].status == "passed"
        assert events[3].summary["total"] == 1
        assert events[3].summary["passed"] == 1
        assert events[3].summary["failed"] == 0
