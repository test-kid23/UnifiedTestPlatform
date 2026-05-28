"""WebSocket connection manager for real-time execution event streaming.

Execution events (StepStarted, StepCompleted, CaseCompleted) are broadcast
to connected WebSocket clients so the frontend can show live progress
without polling.
"""

from __future__ import annotations

import json
from collections import defaultdict
from typing import Any

from fastapi import WebSocket


class ExecutionWSManager:
    """Manages WebSocket connections keyed by execution_id.

    One execution can have multiple viewers (e.g. different browser tabs).
    When the background task produces events, it calls broadcast() to push
    them to all connected clients.
    """

    def __init__(self) -> None:
        self._connections: dict[int, list[WebSocket]] = defaultdict(list)

    async def connect(self, execution_id: int, ws: WebSocket) -> None:
        await ws.accept()
        self._connections[execution_id].append(ws)

    def disconnect(self, execution_id: int, ws: WebSocket) -> None:
        conns = self._connections.get(execution_id, [])
        if ws in conns:
            conns.remove(ws)
        if not conns:
            self._connections.pop(execution_id, None)

    async def broadcast(self, execution_id: int, data: dict[str, Any]) -> None:
        """Push an event to all clients watching this execution."""
        conns = self._connections.get(execution_id, [])
        if not conns:
            return
        # Use default=str for datetime/other non-serializable types
        payload = json.dumps(data, default=str)
        dead: list[WebSocket] = []
        for ws in conns:
            try:
                await ws.send_text(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(execution_id, ws)


# Singleton instance shared across the application
execution_ws: ExecutionWSManager = ExecutionWSManager()
