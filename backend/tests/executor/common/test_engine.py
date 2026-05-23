from __future__ import annotations

from collections.abc import AsyncIterator
from unittest.mock import MagicMock, patch

import pytest

from app.executor.common.engine import (
    CaseCompleted,
    CaseStarted,
    ExecutionEvent,
    StepCompleted,
    StepStarted,
    execute_plan,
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

        with patch("app.executor.common.engine.StepRunner") as mock_cls:
            mock_runner = mock_cls.return_value
            mock_runner.run_steps.return_value = _event_stream()
            mock_runner.context = MagicMock()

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
        events = [e async for e in execute_plan(1, [], {})]
        assert len(events) == 0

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

        # Events that StepRunner.run_steps will yield (execution_id/case_id=0, patched by engine)
        step_started = StepStarted(
            execution_id=0, case_id=0, step_order=1,
            step_type="api", description="POST /login",
        )
        step_completed = StepCompleted(
            execution_id=0, case_id=0, step_order=1,
            status="passed", duration_ms=100.0, message="200 OK",
        )

        with patch("app.executor.common.engine.StepRunner") as mock_cls:
            mock_runner = mock_cls.return_value
            mock_runner.run_steps.return_value = _event_stream(step_started, step_completed)
            mock_runner.context = MagicMock()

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
