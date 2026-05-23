from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

from app.core.config import get_settings

settings = get_settings()


class AllureWriter:
    """生成 Allure 结果 JSON 文件。

    用法:
        writer = AllureWriter(execution_id="exec-123")
        await writer.start_case("搜索测试")
        await writer.add_step("GET /search", "passed", {"url": "..."})
        await writer.add_step("断言状态码", "failed", {"expected": 200, "actual": 404})
        await writer.finish_case()
    """

    def __init__(self, execution_id: str):
        self.execution_id = execution_id
        self.results_dir = Path(settings.allure_results_dir) / execution_id
        self.results_dir.mkdir(parents=True, exist_ok=True)
        self._current_case: dict[str, Any] | None = None
        self._case_uuid: str | None = None
        self._step_order: int = 0

    async def start_case(self, name: str, description: str = "") -> str:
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

    async def add_step(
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

    async def attach_screenshot(self, name: str, path: str) -> None:
        if self._current_case is None:
            return
        self._current_case.setdefault("attachments", []).append({
            "name": name,
            "source": path,
            "type": "image/png",
        })

    async def finish_case(self) -> str | None:
        """完成当前用例，写 JSON 到磁盘，返回文件路径"""
        if self._current_case is None:
            return None
        self._current_case["stop"] = int(datetime.now(UTC).timestamp() * 1000)
        filepath = self.results_dir / f"{self._case_uuid}-result.json"
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(self._current_case, f, ensure_ascii=False, indent=2)
        self._current_case = None
        self._case_uuid = None
        return str(filepath)
