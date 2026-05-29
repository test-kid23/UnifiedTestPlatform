from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

from app.core.config import get_settings
from app.executor.common.event_sink import EventSink
from app.executor.common.events import (
    CaseCompleted,
    CaseStarted,
    StepCompleted,
    StepStarted,
)

settings = get_settings()


class AllureWriter(EventSink):
    """生成 Allure 结果 JSON 文件，并在执行结束后通过 ReportService 生成 HTML 报告。

    用法:
        writer = AllureWriter(execution_id="exec-123")
        # 作为 EventSink 传给 execute_plan(sinks=[writer])
    """

    def __init__(self, execution_id: str):
        self.execution_id = execution_id
        self.results_dir = Path(settings.allure_results_dir) / execution_id
        self.results_dir.mkdir(parents=True, exist_ok=True)
        self._current_case: dict[str, Any] | None = None
        self._case_uuid: str | None = None
        self._step_order: int = 0
        self._step_descriptions: dict[int, str] = {}

    # ── EventSink protocol ──────────────────────────────────────

    async def on_case_started(self, event: CaseStarted) -> None:
        """Receive CaseStarted event from engine, begin Allure case."""
        await self._start_case(event.name)

    async def on_step_started(self, event: StepStarted) -> None:
        """Receive StepStarted event — track step description for later use."""
        self._step_descriptions[event.step_order] = event.description

    async def on_step_completed(self, event: StepCompleted) -> None:
        """Receive StepCompleted event, add Allure step."""
        details: dict[str, Any] = {}
        if event.request:
            details.update(event.request)
        desc = self._step_descriptions.get(event.step_order, "")
        await self._add_step(
            desc or f"{event.step_type} step #{event.step_order}",
            event.status,
            details,
        )

    async def on_case_completed(self, event: CaseCompleted) -> None:
        """Receive CaseCompleted event, finalize and write JSON to disk."""
        await self._finish_case()

    # ── Internal writer methods ─────────────────────────────────

    async def _start_case(self, name: str, description: str = "") -> str:
        """开始一个用例，返回 uuid"""
        self._case_uuid = str(uuid.uuid4())
        self._step_order = 0
        self._current_case = {
            "uuid": self._case_uuid,
            "name": name,
            "description": description,
            "status": "passed",
            "start": int(datetime.now(UTC).timestamp() * 1000),
            "steps": [],
        }
        return self._case_uuid

    async def _add_step(
        self,
        name: str,
        status: Literal["passed", "failed", "broken", "skipped"],
        details: dict[str, Any] | None = None,
    ) -> None:
        if self._current_case is None:
            return
        self._step_order += 1
        step = {
            "name": name,
            "status": status,
            "stage": "finished",
            "start": int(datetime.now(UTC).timestamp() * 1000),
            "stop": int(datetime.now(UTC).timestamp() * 1000),
            "steps": [],
        }
        if details:
            step["parameters"] = [{"name": k, "value": str(v)} for k, v in details.items()]
        self._current_case["steps"].append(step)
        # 如果任何步骤失败，用例状态置为 failed
        if status in ("failed", "broken"):
            self._current_case["status"] = status

    async def _finish_case(self) -> str | None:
        """完成当前用例，写 JSON 到磁盘，返回文件路径"""
        if self._current_case is None:
            return None
        self._current_case["stop"] = int(datetime.now(UTC).timestamp() * 1000)
        filepath = self.results_dir / f"{self._case_uuid}-result.json"
        with filepath.open("w", encoding="utf-8") as f:
            json.dump(self._current_case, f, ensure_ascii=False, indent=2)
        self._current_case = None
        self._case_uuid = None
        return str(filepath)

    # ── Deprecated public API (kept for backward compat) ────────

    async def start_case(self, name: str, description: str = "") -> str:
        return await self._start_case(name, description)

    async def add_step(
        self,
        name: str,
        status: Literal["passed", "failed", "broken", "skipped"],
        details: dict[str, Any] | None = None,
    ) -> None:
        await self._add_step(name, status, details)

    async def attach_screenshot(self, name: str, path: str) -> None:
        if self._current_case is None:
            return
        self._current_case.setdefault("attachments", []).append({
            "name": name,
            "source": path,
            "type": "image/png",
        })

    async def finish_case(self) -> str | None:
        return await self._finish_case()
