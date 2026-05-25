"""WebSocket manager for real-time recording event streaming.

Broadcasts captured browser actions to connected frontend clients
during a recording session.
"""

from __future__ import annotations

import asyncio
import time
from typing import Any

from fastapi import WebSocket


class WebSocketManager:
    """Manage WebSocket connections and broadcast recording events."""

    def __init__(self) -> None:
        self.connections: set[WebSocket] = set()
        self.is_recording: bool = False
        self.proxy_port: int = 8888
        self._loop: asyncio.AbstractEventLoop | None = None

    def _get_loop(self) -> asyncio.AbstractEventLoop:
        if self._loop is None:
            self._loop = asyncio.get_event_loop()
        return self._loop

    @property
    def active_connections(self) -> int:
        """Number of currently connected WebSocket clients."""
        return len(self.connections)

    async def connect(self, websocket: WebSocket) -> None:
        """Accept an incoming WebSocket connection and register it."""
        await websocket.accept()
        self.connections.add(websocket)

    def disconnect(self, websocket: WebSocket) -> None:
        """Remove a client from the connections set."""
        self.connections.discard(websocket)

    async def broadcast(self, event_type: str, data: dict[str, Any]) -> None:
        """Send an event to all connected clients."""
        message = self._build_event_message(event_type, data)
        stale: list[WebSocket] = []
        for connection in self.connections:
            try:
                await connection.send_json(message)
            except Exception:
                stale.append(connection)
        for ws in stale:
            self.connections.discard(ws)

    def _build_event_message(self, event_type: str, data: dict[str, Any]) -> dict[str, Any]:
        """Create a structured event message envelope."""
        return {
            "type": event_type,
            "data": data,
            "timestamp": time.time(),
        }
