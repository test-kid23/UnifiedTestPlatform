"""Shared execution event handler.

Consolidates event → result dict → DB write → WebSocket broadcast.
Extracted from case_service.py and plan_service.py which had ~80-line
near-duplicates of this logic, with plan_service missing WebSocket broadcast.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.executor.common.events import CaseCompleted, StepCompleted, StepStarted
from app.services.ws_manager import execution_ws


@dataclass
class ExecutionEventHandler:
    """Handles engine events: builds step/case result dicts, writes to DB, broadcasts via WebSocket.

    Each method persists the current state to execution.result_json (for GET-based
    fallback) and pushes a typed message via WebSocket (for real-time UI updates).

    Usage:
        handler = ExecutionEventHandler(
            execution_id=exec_id, session=session,
            execution=execution, case_name=name,
        )
        async for event in execute_plan(...):
            if isinstance(event, StepStarted):
                await handler.handle_step_started(event, case_id)
            elif isinstance(event, StepCompleted):
                await handler.handle_step_completed(event, case_id)
            elif isinstance(event, CaseCompleted):
                await handler.handle_case_completed(event, case_id)
    """

    execution_id: int
    session: AsyncSession
    execution: Any  # Execution ORM object
    case_name: str = ""

    _case_steps: list[dict] = field(default_factory=list)

    # ─── StepStarted ──────────────────────────────────────────

    async def handle_step_started(self, event: StepStarted, case_id: int) -> dict:
        """Record a step as 'running', persist to DB, broadcast to WS clients."""
        step_entry: dict = {
            "order": event.step_order,
            "type": event.step_type,
            "status": "running",
            "description": event.description,
            "duration_ms": 0.0,
            "message": "",
            "request": event.request_preview,
            "response": None,
            "validations": None,
            "extractions": None,
        }
        self._case_steps.append(step_entry)

        self.execution.status = "running"
        self.execution.result_json = json.dumps([{
            "case_id": case_id,
            "case_name": self.case_name,
            "status": "running",
            "duration_ms": 0.0,
            "summary": {},
            "steps": list(self._case_steps),
        }])
        await self.session.commit()

        await execution_ws.broadcast(self.execution_id, {
            "type": "step_started",
            "case_id": case_id,
            "case_name": self.case_name,
            "step": step_entry,
        })
        return step_entry

    # ─── StepCompleted ────────────────────────────────────────

    async def handle_step_completed(self, event: StepCompleted, case_id: int) -> dict:
        """Update the matching 'running' step, or append if no match. Persist + broadcast."""
        updated = False
        for s in self._case_steps:
            if s["order"] == event.step_order and s.get("status") == "running":
                s["status"] = event.status
                s["duration_ms"] = event.duration_ms
                s["message"] = event.message
                s["request"] = event.request
                s["response"] = event.response
                s["validations"] = event.validations
                s["extractions"] = event.extractions
                s["screenshot_path"] = event.screenshot_path
                s.pop("description", None)
                updated = True
                break

        if not updated:
            desc = (
                f"{event.request.get('method', '')} {event.request.get('url', '')}".strip()
                if event.request else ""
            )
            step_entry: dict = {
                "order": event.step_order,
                "type": event.step_type,
                "status": event.status,
                "duration_ms": event.duration_ms,
                "message": event.message,
                "description": desc,
                "request": event.request,
                "response": event.response,
                "validations": event.validations,
                "extractions": event.extractions,
            }
            self._case_steps.append(step_entry)

        self.execution.result_json = json.dumps([{
            "case_id": case_id,
            "case_name": self.case_name,
            "status": "running",
            "duration_ms": 0.0,
            "summary": {},
            "steps": list(self._case_steps),
        }])
        await self.session.commit()

        last_step = self._case_steps[-1] if self._case_steps else {}
        await execution_ws.broadcast(self.execution_id, {
            "type": "step_completed",
            "case_id": case_id,
            "case_name": self.case_name,
            "step": last_step,
        })
        return last_step

    # ─── CaseCompleted ────────────────────────────────────────

    async def handle_case_completed(self, event: CaseCompleted, case_id: int) -> dict:
        """Finalize the case result, update execution counts, persist + broadcast."""
        result: dict = {
            "case_id": case_id,
            "case_name": self.case_name,
            "status": event.status,
            "duration_ms": event.duration_ms,
            "summary": event.summary,
            "steps": self._case_steps,
        }

        self.execution.status = event.status
        self.execution.passed_cases = event.summary.get("passed", 0)
        self.execution.failed_cases = event.summary.get("failed", 0)
        self.execution.broken_cases = event.summary.get("broken", 0)
        self.execution.duration_ms = event.duration_ms
        self.execution.result_json = json.dumps([result])
        await self.session.commit()

        await execution_ws.broadcast(self.execution_id, {
            "type": "case_completed",
            "case_id": case_id,
            "case_name": self.case_name,
            "status": event.status,
            "duration_ms": event.duration_ms,
            "summary": event.summary,
            "steps": self._case_steps,
        })
        return result

    @property
    def steps(self) -> list[dict]:
        return self._case_steps
