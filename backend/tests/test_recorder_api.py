"""Tests for recorder API endpoints — start / stop / status."""

from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient

from app.recorder.proxy_server import RecorderBrowser
from app.recorder.ws_manager import WebSocketManager


async def _register_and_login(
    client: AsyncClient, username: str, email: str
) -> str:
    """Helper: register a user and return an access token."""
    payload = {
        "username": username,
        "email": email,
        "password": "securepassword123",
    }
    response = await client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 200
    return str(response.json()["data"]["access_token"])


async def _create_project(client: AsyncClient, token: str) -> int:
    """Helper: create a project and return its ID."""
    headers = {"Authorization": f"Bearer {token}"}
    payload = {"name": "Recorder Test Project", "description": "For recorder testing"}
    response = await client.post("/api/v1/projects", json=payload, headers=headers)
    assert response.status_code == 201
    return int(response.json()["data"]["id"])


class TestRecorderAPI:
    """Recorder API integration tests."""

    @pytest.mark.asyncio
    async def test_recorder_status_returns_not_recording(self, client: AsyncClient) -> None:
        """GET /status returns is_recording=False when no session is active."""
        token = await _register_and_login(
            client, "recorder_status_user", "recorder_status@example.com"
        )
        project_id = await _create_project(client, token)
        headers = {"Authorization": f"Bearer {token}"}

        response = await client.get(
            f"/api/v1/projects/{project_id}/recorder/status", headers=headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 0
        assert data["data"]["is_recording"] is False

    @pytest.mark.asyncio
    async def test_recorder_start_launches_browser(self, client: AsyncClient) -> None:
        """POST /start begins a recording session and launches browser."""
        token = await _register_and_login(
            client, "recorder_start_user", "recorder_start@example.com"
        )
        project_id = await _create_project(client, token)
        headers = {"Authorization": f"Bearer {token}"}

        # Mock the browser start to avoid launching a real browser in tests
        with patch.object(RecorderBrowser, "start", new_callable=AsyncMock) as mock_start:
            mock_start.return_value = None

            payload = {"url": "https://example.com"}
            response = await client.post(
                f"/api/v1/projects/{project_id}/recorder/start",
                json=payload,
                headers=headers,
            )
            assert response.status_code == 200
            data = response.json()
            assert data["code"] == 0
            assert "browser launched" in data["data"]["message"].lower()
            assert data["data"]["target_url"] == "https://example.com"
            mock_start.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_recorder_stop_returns_steps(self, client: AsyncClient) -> None:
        """POST /stop ends recording and returns captured steps."""
        token = await _register_and_login(
            client, "recorder_stop_user", "recorder_stop@example.com"
        )
        project_id = await _create_project(client, token)
        headers = {"Authorization": f"Bearer {token}"}

        # Mock both start and stop
        with patch.object(RecorderBrowser, "start", new_callable=AsyncMock) as mock_start, \
             patch.object(RecorderBrowser, "stop", new_callable=AsyncMock) as mock_stop:
            mock_start.return_value = None
            mock_stop.return_value = [
                {"action": "click", "selector": "#btn", "value": ""}
            ]

            # Start
            await client.post(
                f"/api/v1/projects/{project_id}/recorder/start",
                json={"url": "https://example.com"},
                headers=headers,
            )

            # Stop
            response = await client.post(
                f"/api/v1/projects/{project_id}/recorder/stop",
                headers=headers,
            )
            assert response.status_code == 200
            data = response.json()
            assert data["code"] == 0
            assert "steps" in data["data"]
            mock_stop.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_recorder_requires_auth(self, client: AsyncClient) -> None:
        """Recorder endpoints require authentication."""
        # No auth header
        response = await client.get("/api/v1/projects/1/recorder/status")
        assert response.status_code == 401

        response = await client.post(
            "/api/v1/projects/1/recorder/start",
            json={"url": "https://example.com"},
        )
        assert response.status_code == 401


class TestWebSocketManagerSingleton:
    """Test the WebSocket manager is properly shared across the app."""

    def test_ws_manager_has_expected_properties(self) -> None:
        mgr = WebSocketManager()
        assert hasattr(mgr, "is_recording")
        assert hasattr(mgr, "connections")
        assert hasattr(mgr, "proxy_port")
        assert callable(mgr.connect)
        assert callable(mgr.disconnect)
        assert callable(mgr.broadcast)


class TestRecorderBrowserInit:
    """Test RecorderBrowser initialization and state."""

    def test_browser_has_expected_properties(self) -> None:
        browser = RecorderBrowser()
        assert hasattr(browser, "playwright")
        assert hasattr(browser, "browser")
        assert hasattr(browser, "context")
        assert hasattr(browser, "page")
        assert callable(browser.start)
        assert callable(browser.stop)
        assert callable(browser.get_steps)
