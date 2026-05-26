"""EventSink protocol — defines how engine events are consumed by persistence adapters.

AllureWriter, DBSink, and WebSocketSink all satisfy this interface.
Engine accepts optional sinks and calls their hooks at the right lifecycle points.
"""

from __future__ import annotations

from typing import Any


class EventSink:
    """Protocol for consuming execution events from the engine.

    Each hook has a no-op default — override only the hooks you need.
    This allows engine to accept multiple sinks (Allure, DB, WebSocket) without
    knowing their internals.
    """

    async def on_case_started(self, event: Any) -> None:
        """Called when a test case begins execution."""

    async def on_step_started(self, event: Any) -> None:
        """Called when a step begins."""

    async def on_step_completed(self, event: Any) -> None:
        """Called when a step completes (pass/fail/broken)."""

    async def on_case_completed(self, event: Any) -> None:
        """Called when a test case finishes."""

    async def on_error(self, message: str) -> None:
        """Called on non-recoverable execution errors."""
