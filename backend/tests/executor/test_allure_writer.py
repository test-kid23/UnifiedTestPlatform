from __future__ import annotations

import json
from pathlib import Path

from pytest import MonkeyPatch

from app.executor.common.allure_writer import AllureWriter, settings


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
