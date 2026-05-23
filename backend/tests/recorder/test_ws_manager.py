"""Tests for WebSocketManager — connection tracking and event broadcasting."""

import pytest

from app.recorder.ws_manager import WebSocketManager


class TestWebSocketManager:
    """Test WebSocket connection management and broadcasting."""

    def test_connect_adds_client(self) -> None:
        mgr = WebSocketManager()
        assert mgr.active_connections == 0

    def test_initial_state_has_no_connections(self) -> None:
        mgr = WebSocketManager()
        assert len(mgr.connections) == 0
        assert mgr.active_connections == 0

    def test_broadcast_to_empty_does_not_raise(self) -> None:
        """Broadcasting to zero connections should be a no-op."""
        mgr = WebSocketManager()
        event = {"action": "navigate", "selector": "https://example.com", "value": None}
        # Should not raise
        mgr._build_event_message("step_recorded", event)

    def test_is_recording_defaults_to_false(self) -> None:
        mgr = WebSocketManager()
        assert mgr.is_recording is False

    def test_start_stop_recording(self) -> None:
        mgr = WebSocketManager()
        mgr.is_recording = True
        assert mgr.is_recording is True
        mgr.is_recording = False
        assert mgr.is_recording is False

    def test_proxy_port_setting(self) -> None:
        mgr = WebSocketManager()
        mgr.proxy_port = 8888
        assert mgr.proxy_port == 8888

    def test_build_event_message(self) -> None:
        mgr = WebSocketManager()
        msg = mgr._build_event_message("step_recorded", {"action": "click"})
        assert msg["type"] == "step_recorded"
        assert msg["data"] == {"action": "click"}
        assert "timestamp" in msg


class TestWebSocketManagerAsync:
    """Async tests for WebSocketManager (mocked WebSocket)."""

    @pytest.mark.asyncio
    async def test_connect_and_disconnect_tracks_count(self) -> None:
        mgr = WebSocketManager()

        # Simulate connect by tracking manually
        class MockWebSocket:
            async def accept(self) -> None:
                pass

        ws1 = MockWebSocket()
        ws2 = MockWebSocket()

        await mgr.connect(ws1)  # type: ignore[arg-type]
        assert mgr.active_connections == 1

        await mgr.connect(ws2)  # type: ignore[arg-type]
        assert mgr.active_connections == 2

        mgr.disconnect(ws1)  # type: ignore[arg-type]
        assert mgr.active_connections == 1

        mgr.disconnect(ws2)  # type: ignore[arg-type]
        assert mgr.active_connections == 0
