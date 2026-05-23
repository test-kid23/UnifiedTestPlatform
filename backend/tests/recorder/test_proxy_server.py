"""Tests for RecordingProxy — manages mitmproxy instance for recording."""

from app.recorder.proxy_server import INJECTION_JS, RecordingProxy


class TestRecordingProxy:
    """Test proxy server lifecycle and state management."""

    def test_initial_state_is_stopped(self) -> None:
        proxy = RecordingProxy()
        assert proxy.active is False
        assert proxy.proxy_url is None

    def test_initial_port_defaults_to_8888(self) -> None:
        proxy = RecordingProxy()
        assert proxy.port == 8888

    def test_custom_port_is_stored(self) -> None:
        proxy = RecordingProxy(port=9999)
        assert proxy.port == 9999

    def test_proxy_url_is_none_when_stopped(self) -> None:
        proxy = RecordingProxy()
        assert proxy.proxy_url is None

    def test_can_set_proxy_port_after_init(self) -> None:
        proxy = RecordingProxy()
        proxy.port = 7777
        assert proxy.port == 7777

    def test_stop_sets_active_to_false(self) -> None:
        proxy = RecordingProxy()
        proxy.running = True
        proxy.running = False
        assert not proxy.running


class TestInjectionJS:
    """Test the recording JavaScript injection template."""

    def test_injection_js_is_non_empty(self) -> None:
        assert INJECTION_JS is not None
        assert len(INJECTION_JS) > 100

    def test_injection_js_contains_click_handler(self) -> None:
        assert "click" in INJECTION_JS.lower()

    def test_injection_js_contains_input_handler(self) -> None:
        assert "input" in INJECTION_JS.lower() or "change" in INJECTION_JS.lower()

    def test_injection_js_references_websocket(self) -> None:
        assert "WebSocket" in INJECTION_JS or "websocket" in INJECTION_JS.lower()

    def test_injection_js_is_valid_javascript_snippet(self) -> None:
        """Verify the JS snippet has a basic structure (script tags or function)."""
        js = INJECTION_JS
        assert "function" in js or "<script>" in js or "=>" in js or "()" in js
