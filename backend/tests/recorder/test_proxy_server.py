"""Tests for RecorderBrowser — Playwright native browser recording."""

import pytest

from app.recorder.proxy_server import RECORDING_JS, RecorderBrowser


class TestRecorderBrowserInit:
    """Test RecorderBrowser initialization and state management."""

    def test_initial_state_has_expected_attributes(self) -> None:
        browser = RecorderBrowser()
        assert browser.playwright is None
        assert browser.browser is None
        assert browser.context is None
        assert browser.page is None
        assert browser._ws_manager is None
        assert browser._steps == []

    def test_get_steps_returns_empty_list_initially(self) -> None:
        browser = RecorderBrowser()
        assert browser.get_steps_sync() == []

    def test_stop_when_not_started_does_not_raise(self) -> None:
        browser = RecorderBrowser()
        # Should not raise even though browser was never launched
        browser.stop_sync()


class TestRecorderBrowserMethods:
    """Test that RecorderBrowser has the expected callable methods."""

    def test_has_start_method(self) -> None:
        browser = RecorderBrowser()
        assert callable(browser.start)

    def test_has_stop_method(self) -> None:
        browser = RecorderBrowser()
        assert callable(browser.stop)

    def test_has_get_steps_method(self) -> None:
        browser = RecorderBrowser()
        assert callable(browser.get_steps)


class TestRecordingJS:
    """Test the recording JavaScript injection template."""

    def test_recording_js_is_non_empty(self) -> None:
        assert RECORDING_JS is not None
        assert len(RECORDING_JS) > 100

    def test_recording_js_contains_click_handler(self) -> None:
        assert "click" in RECORDING_JS.lower()

    def test_recording_js_contains_change_handler(self) -> None:
        assert "change" in RECORDING_JS.lower()

    def test_recording_js_contains_submit_handler(self) -> None:
        assert "submit" in RECORDING_JS.lower()

    def test_recording_js_references_utp_steps(self) -> None:
        assert "__utp_steps" in RECORDING_JS

    def test_recording_js_references_exposed_function(self) -> None:
        assert "utpRecordAction" in RECORDING_JS

    def test_recording_js_references_add_init_script_compatible(self) -> None:
        """Verify JS is a plain script (no <script> tags) for add_init_script."""
        assert "<script>" not in RECORDING_JS
        assert "</script>" not in RECORDING_JS


class TestRecorderBrowserOnAction:
    """Test the _on_action callback parsing logic."""

    @pytest.mark.asyncio
    async def test_on_action_parses_click_event(self) -> None:
        import json

        browser = RecorderBrowser()
        event_json = json.dumps({
            "action": "click",
            "selector": "#myButton",
            "value": "",
            "url": "https://example.com/page",
        })
        await browser._on_action(event_json)
        assert len(browser._steps) == 1
        assert browser._steps[0]["action"] == "click"
        assert browser._steps[0]["selector"] == "#myButton"
        assert browser._steps[0]["value"] == ""

    @pytest.mark.asyncio
    async def test_on_action_parses_select_option_event(self) -> None:
        import json

        browser = RecorderBrowser()
        event_json = json.dumps({
            "action": "select_option",
            "selector": "#country",
            "value": "CN",
            "url": "https://example.com/form",
        })
        await browser._on_action(event_json)
        assert len(browser._steps) == 1
        assert browser._steps[0]["action"] == "select_option"
        assert browser._steps[0]["selector"] == "#country"
        assert browser._steps[0]["value"] == "CN"

    @pytest.mark.asyncio
    async def test_on_action_appends_multiple_steps(self) -> None:
        import json

        browser = RecorderBrowser()
        await browser._on_action(json.dumps({
            "action": "click", "selector": "#a", "value": "", "url": "https://x.com"
        }))
        await browser._on_action(json.dumps({
            "action": "fill", "selector": "#b", "value": "hello", "url": "https://x.com"
        }))
        assert len(browser._steps) == 2
        assert browser._steps[0]["action"] == "click"
        assert browser._steps[1]["action"] == "fill"

    @pytest.mark.asyncio
    async def test_on_action_defaults_action_to_click_when_missing(self) -> None:
        import json

        browser = RecorderBrowser()
        event_json = json.dumps({
            "selector": "#btn",
            "value": "",
        })
        await browser._on_action(event_json)
        assert browser._steps[0]["action"] == "click"


class TestGetStepsSync:
    """Test synchronous step retrieval."""

    def test_get_steps_sync_returns_steps(self) -> None:
        browser = RecorderBrowser()
        browser._steps = [
            {"action": "click", "selector": "#x", "value": ""},
            {"action": "fill", "selector": "#y", "value": "test"},
        ]
        result = browser.get_steps_sync()
        assert len(result) == 2
        assert result[0]["action"] == "click"
        assert result[1]["value"] == "test"
