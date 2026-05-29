from __future__ import annotations

import json
from pathlib import Path

from pytest import MonkeyPatch

from app.executor.common.allure_writer import AllureWriter, settings
from app.executor.common.events import (
    CaseCompleted,
    CaseStarted,
    StepCompleted,
    StepStarted,
)


class TestAllureWriter:
    async def test_write_complete_case(
        self, tmp_path: Path, monkeypatch: MonkeyPatch
    ) -> None:
        monkeypatch.setattr(settings, "allure_results_dir", str(tmp_path))
        writer = AllureWriter(execution_id="exec-1")
        uuid = await writer.start_case("搜索测试")
        await writer.add_step("GET /search", "passed", {"url": "http://example.com"})
        await writer.add_step("断言状态码", "failed", {"expected": 200, "actual": 404})
        await writer.add_step("清理数据", "passed")
        filepath = await writer.finish_case()

        assert filepath is not None
        result_file = tmp_path / "exec-1" / f"{uuid}-result.json"
        assert result_file.exists()

        data = json.loads(result_file.read_text(encoding="utf-8"))
        assert data["name"] == "搜索测试"
        assert data["status"] == "failed"
        assert len(data["steps"]) == 3
        assert data["uuid"] == uuid

    async def test_all_passed(
        self, tmp_path: Path, monkeypatch: MonkeyPatch
    ) -> None:
        monkeypatch.setattr(settings, "allure_results_dir", str(tmp_path))
        writer = AllureWriter(execution_id="exec-2")
        await writer.start_case("简单测试")
        await writer.add_step("步骤1", "passed")
        await writer.add_step("步骤2", "passed")
        filepath = await writer.finish_case()

        assert filepath is not None
        result_file = next((tmp_path / "exec-2").rglob("*-result.json"))
        data = json.loads(result_file.read_text(encoding="utf-8"))
        assert data["status"] == "passed"

    async def test_event_sink_protocol(
        self, tmp_path: Path, monkeypatch: MonkeyPatch
    ) -> None:
        """Verify AllureWriter works as an EventSink receiving engine events."""
        monkeypatch.setattr(settings, "allure_results_dir", str(tmp_path))
        writer = AllureWriter(execution_id="exec-3")

        await writer.on_case_started(CaseStarted(
            execution_id=3, case_id=1, name="登录测试", total_steps=2,
        ))
        await writer.on_step_started(StepStarted(
            execution_id=3, case_id=1, step_order=1,
            step_type="api", description="POST /login",
        ))
        await writer.on_step_completed(StepCompleted(
            execution_id=3, case_id=1, step_order=1,
            step_type="api", status="passed", duration_ms=150.0,
            request={"method": "POST", "url": "/login"},
        ))
        await writer.on_step_started(StepStarted(
            execution_id=3, case_id=1, step_order=2,
            step_type="api", description="断言响应",
        ))
        await writer.on_step_completed(StepCompleted(
            execution_id=3, case_id=1, step_order=2,
            step_type="api", status="failed", duration_ms=5.0,
        ))
        await writer.on_case_completed(CaseCompleted(
            execution_id=3, case_id=1, status="failed",
            duration_ms=155.0, summary={"passed": 1, "failed": 1},
        ))

        results = list((tmp_path / "exec-3").glob("*-result.json"))
        assert len(results) == 1
        data = json.loads(results[0].read_text(encoding="utf-8"))
        assert data["name"] == "登录测试"
        assert data["status"] == "failed"
        assert len(data["steps"]) == 2
