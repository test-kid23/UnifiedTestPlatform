"""Recording session management — replaces module-level globals with dependency injection.

Each project gets one RecordingSession that encapsulates all recording state:
browser, WebSocket manager, captured steps, and metadata.

SessionManager is injected via FastAPI Depends, eliminating the need for
module-level mutable state in recorder.py.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from app.recorder.proxy_server import RecorderBrowser
from app.recorder.ws_manager import WebSocketManager


class RecordingSession:
    """All state for a single project's recording session."""

    def __init__(self, project_id: int) -> None:
        self.project_id = project_id
        self.ws_manager = WebSocketManager()
        self.recorder = RecorderBrowser()
        self.steps: list[dict[str, Any]] = []
        self.is_recording = False
        self.target_url: str | None = None
        self.started_by: int | None = None
        self.started_at: datetime | None = None

    def reset(self) -> None:
        """Clear session state for a fresh recording."""
        self.steps.clear()
        self.is_recording = False
        self.target_url = None
        self.started_by = None
        self.started_at = None


class SessionManager:
    """Manage recording sessions keyed by project_id.

    One project = one active session at a time.
    Injected via FastAPI Depends for testability and isolation.
    """

    def __init__(self) -> None:
        self._sessions: dict[int, RecordingSession] = {}

    def get_or_create(self, project_id: int) -> RecordingSession:
        """Get existing session or create a new one for the project."""
        if project_id not in self._sessions:
            self._sessions[project_id] = RecordingSession(project_id)
        return self._sessions[project_id]

    def get(self, project_id: int) -> RecordingSession | None:
        """Get the session for a project, or None."""
        return self._sessions.get(project_id)

    def remove(self, project_id: int) -> None:
        """Remove a session (e.g. after stopping recording)."""
        self._sessions.pop(project_id, None)


# Module-level singleton shared across requests.
# This replaces the three separate globals (_ws_manager, _recorder, _recorded_steps)
# with one well-defined seam that can be overridden in tests.
_session_manager = SessionManager()


def get_session_manager() -> SessionManager:
    """FastAPI dependency: inject the shared SessionManager."""
    return _session_manager
