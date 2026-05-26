"""Tests for recorder API endpoints — start / stop / status."""

from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient


async def _register_and_login(
    client: AsyncClient, username: str, email: str
) -> str:
    payload = {
        "username": username,
        "email": email,
        "password": "securepassword123",
    }
    response = await client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 200
    return str(response.json()["data"]["access_token"])


async def _create_project(client: AsyncClient, token: str) -> int:
    headers = {"Authorization": f"Bearer {token}"}
    payload = {"name": "Recorder Test Project", "description": "For recorder testing"}
    response = await client.post("/api/v1/projects", json=payload, headers=headers)
    assert response.status_code == 201
    return int(response.json()["data"]["id"])


class TestRecorderAPI:
    """Recorder API integration tests with SessionManager mocking."""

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

        with patch(
            "app.recorder.session.RecorderBrowser.start", new_callable=AsyncMock
        ) as mock_start:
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

        with patch(
            "app.recorder.session.RecorderBrowser.start", new_callable=AsyncMock
        ) as mock_start, patch(
            "app.recorder.session.RecorderBrowser.stop", new_callable=AsyncMock
        ) as mock_stop:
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
        response = await client.get("/api/v1/projects/1/recorder/status")
        assert response.status_code == 401

        response = await client.post(
            "/api/v1/projects/1/recorder/start",
            json={"url": "https://example.com"},
        )
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_sessions_are_isolated_by_project(self, client: AsyncClient) -> None:
        """Different projects get different recording sessions."""
        token = await _register_and_login(
            client, "session_iso_user", "session_iso@example.com"
        )
        p1 = await _create_project(client, token)
        # Create second project
        headers = {"Authorization": f"Bearer {token}"}
        resp = await client.post(
            "/api/v1/projects", json={"name": "Session Iso P2"}, headers=headers
        )
        p2 = int(resp.json()["data"]["id"])

        with patch(
            "app.recorder.session.RecorderBrowser.start", new_callable=AsyncMock
        ) as mock_start, patch(
            "app.recorder.session.RecorderBrowser.stop", new_callable=AsyncMock
        ) as mock_stop:
            mock_start.return_value = None
            mock_stop.return_value = []

            # Start recording in project 1
            await client.post(
                f"/api/v1/projects/{p1}/recorder/start",
                json={"url": "https://p1.example.com"},
                headers=headers,
            )

            # Project 2 status should not show recording from project 1
            resp = await client.get(
                f"/api/v1/projects/{p2}/recorder/status", headers=headers
            )
            assert resp.json()["data"]["is_recording"] is False

            # Project 1 status should show recording
            resp = await client.get(
                f"/api/v1/projects/{p1}/recorder/status", headers=headers
            )
            assert resp.json()["data"]["is_recording"] is True


class TestWebSocketManagerProperties:
    """Test the WebSocket manager has expected properties."""

    def test_ws_manager_has_expected_properties(self) -> None:
        from app.recorder.ws_manager import WebSocketManager
        mgr = WebSocketManager()
        assert hasattr(mgr, "is_recording")
        assert hasattr(mgr, "connections")
        assert callable(mgr.connect)
        assert callable(mgr.disconnect)
        assert callable(mgr.broadcast)


class TestRecorderBrowserProperties:
    """Test RecorderBrowser initialization and state."""

    def test_browser_has_expected_properties(self) -> None:
        from app.recorder.proxy_server import RecorderBrowser
        browser = RecorderBrowser()
        assert hasattr(browser, "_pw")
        assert hasattr(browser, "_browser")
        assert callable(browser.start)
        assert callable(browser.stop)
        assert callable(browser.get_steps)


class TestSessionManager:
    """Test the SessionManager itself."""

    def test_get_or_create_returns_same_session(self) -> None:
        from app.recorder.session import SessionManager
        mgr = SessionManager()
        s1 = mgr.get_or_create(1)
        s2 = mgr.get_or_create(1)
        assert s1 is s2

    def test_different_projects_get_different_sessions(self) -> None:
        from app.recorder.session import SessionManager
        mgr = SessionManager()
        s1 = mgr.get_or_create(1)
        s2 = mgr.get_or_create(2)
        assert s1 is not s2

    def test_remove_cleans_up(self) -> None:
        from app.recorder.session import SessionManager
        mgr = SessionManager()
        mgr.get_or_create(1)
        assert mgr.get(1) is not None
        mgr.remove(1)
        assert mgr.get(1) is None
