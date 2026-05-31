"""Tests for recorder ActionTranslator — Playwright code → YAML steps."""

import yaml  # type: ignore[import-untyped]

from app.recorder.translator import ActionTranslator


class TestTranslateLine:
    """Test individual line translation from Playwright Python to step dict."""

    def test_translate_goto_returns_navigate_action(self) -> None:
        translator = ActionTranslator()
        result = translator.translate_line('page.goto("https://example.com")')
        assert result is not None
        assert result["type"] == "ui"
        assert result["action"] == "navigate"
        assert result["selector"] == "https://example.com"
        assert result["value"] is None

    def test_translate_click_returns_click_action(self) -> None:
        translator = ActionTranslator()
        result = translator.translate_line('page.click("#login-btn")')
        assert result is not None
        assert result["type"] == "ui"
        assert result["action"] == "click"
        assert result["selector"] == "#login-btn"
        assert result["value"] is None

    def test_translate_fill_returns_fill_action_with_value(self) -> None:
        translator = ActionTranslator()
        result = translator.translate_line('page.fill("input[name=\\"username\\"]", "admin")')
        assert result is not None
        assert result["type"] == "ui"
        assert result["action"] == "fill"
        assert result["selector"] == 'input[name="username"]'
        assert result["value"] == "admin"

    def test_translate_unknown_action_returns_none(self) -> None:
        translator = ActionTranslator()
        result = translator.translate_line("page.something_else('arg')")
        assert result is None

    def test_translate_select_option_returns_select_option_action(self) -> None:
        translator = ActionTranslator()
        result = translator.translate_line('page.select_option("#country", "China")')
        assert result is not None
        assert result["type"] == "ui"
        assert result["action"] == "select_option"
        assert result["selector"] == "#country"
        assert result["value"] == "China"

    def test_translate_press_returns_press_action(self) -> None:
        translator = ActionTranslator()
        result = translator.translate_line('page.press("#search-input", "Enter")')
        assert result is not None
        assert result["type"] == "ui"
        assert result["action"] == "press"
        assert result["selector"] == "#search-input"
        assert result["value"] == "Enter"

    def test_translate_hover_returns_hover_action(self) -> None:
        translator = ActionTranslator()
        result = translator.translate_line('page.hover(".dropdown-menu")')
        assert result is not None
        assert result["type"] == "ui"
        assert result["action"] == "hover"
        assert result["selector"] == ".dropdown-menu"
        assert result["value"] is None

    def test_translate_wait_for_selector_returns_wait_action(self) -> None:
        translator = ActionTranslator()
        result = translator.translate_line('page.wait_for_selector(".loaded-content")')
        assert result is not None
        assert result["type"] == "ui"
        assert result["action"] == "wait_for_selector"
        assert result["selector"] == ".loaded-content"
        assert result["value"] is None


class TestGenerateYAML:
    """Test YAML generation from step dicts."""

    def test_generate_yaml_creates_valid_yaml_structure(self) -> None:
        from typing import Any

        translator = ActionTranslator()
        steps: list[dict[str, Any]] = [
            {"type": "ui", "action": "navigate", "selector": "https://example.com", "value": None},
            {
                "type": "ui",
                "action": "fill",
                "selector": 'input[name="username"]',
                "value": "admin",
            },
            {"type": "ui", "action": "click", "selector": "#login-btn", "value": None},
        ]
        result = translator.generate_yaml(
            steps, name="登录测试", base_url="https://example.com"
        )

        parsed = yaml.safe_load(result)
        assert parsed["name"] == "登录测试"
        assert parsed["description"] == "Playwright recording"
        assert parsed["type"] == "ui"
        assert len(parsed["steps"]) == 3
        assert parsed["steps"][0]["type"] == "ui"
        assert parsed["steps"][0]["action"] == "navigate"
        assert parsed["steps"][1]["action"] == "fill"
        assert parsed["steps"][1]["value"] == "admin"

    def test_generate_yaml_empty_steps(self) -> None:
        translator = ActionTranslator()
        result = translator.generate_yaml([], name="empty", base_url="http://localhost")
        parsed = yaml.safe_load(result)
        assert parsed["steps"] == []

    def test_generate_yaml_includes_metadata(self) -> None:
        translator = ActionTranslator()
        result = translator.generate_yaml(
            [{"type": "ui", "action": "navigate", "selector": "http://localhost", "value": None}],
            name="test",
            base_url="http://localhost",
        )
        assert "name: test" in result
        assert "type: ui" in result


class TestActionMap:
    """Test the ACTION_MAP covers all expected actions."""

    def test_all_expected_actions_are_mapped(self) -> None:
        expected = {
            "page.goto",
            "page.click",
            "page.fill",
            "page.select_option",
            "page.press",
            "page.hover",
            "page.wait_for_selector",
            "page.wait_for_timeout",
            "page.screenshot",
        }
        for action in expected:
            assert (
                action in ActionTranslator.ACTION_MAP
            ), f"Missing mapping for {action}"

    def test_action_map_values_are_unique(self) -> None:
        values = list(ActionTranslator.ACTION_MAP.values())
        assert len(values) == len(set(values)), "Duplicate action values detected"
