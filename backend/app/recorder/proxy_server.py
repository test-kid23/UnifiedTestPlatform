"""Playwright native browser recorder.

Launches a visible Chromium browser, injects recording JS into every page,
and streams captured user actions to the WebSocket manager for real-time
display in the frontend.

Uses Playwright's sync API inside a background thread to avoid Windows
asyncio subprocess issues with SelectorEventLoop.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import threading
import traceback
from typing import TYPE_CHECKING, Any

from playwright.sync_api import sync_playwright

if TYPE_CHECKING:
    from app.recorder.ws_manager import WebSocketManager

RECORDING_JS = """\
window.__utp_steps = [];

function _utpSend(action, selector, value, url) {
    var event = {
        action: action,
        selector: selector || '',
        value: value || '',
        url: url || window.location.href
    };
    window.__utp_steps.push(event);
    if (window.utpRecordAction) {
        window.utpRecordAction(JSON.stringify(event));
    }
}

document.addEventListener('click', function(e) {
    var el = e.target;
    var sel = el.tagName.toLowerCase();
    if (el.id) sel = '#' + el.id;
    else if (el.className && typeof el.className === 'string') {
        sel = el.tagName.toLowerCase() + '.' + el.className.split(' ')[0].trim();
    } else if (el.getAttribute('data-testid')) {
        sel = '[data-testid="' + el.getAttribute('data-testid') + '"]';
    }
    if (!sel || sel === 'undefined') sel = el.tagName.toLowerCase();
    _utpSend('click', sel, null);
}, true);

document.addEventListener('change', function(e) {
    var el = e.target;
    if (el.tagName === 'SELECT') {
        var sel = el.tagName.toLowerCase();
        if (el.id) sel = '#' + el.id;
        _utpSend('select_option', sel, el.value);
    } else if (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA') {
        var sel2 = el.tagName.toLowerCase();
        if (el.id) sel2 = '#' + el.id;
        else if (el.name) sel2 = '[name="' + el.name + '"]';
        _utpSend('fill', sel2, el.value);
    }
}, true);

// Also capture input events for real-time typing detection
document.addEventListener('input', function(e) {
    var el = e.target;
    if (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA') {
        var sel = el.tagName.toLowerCase();
        if (el.id) sel = '#' + el.id;
        else if (el.name) sel = '[name="' + el.name + '"]';
        _utpSend('fill', sel, el.value);
    }
}, true);

document.addEventListener('submit', function(e) {
    var el = e.target;
    var sel = el.tagName.toLowerCase();
    if (el.id) sel = '#' + el.id;
    _utpSend('submit', sel, null);
}, true);
"""


class RecorderBrowser:
    """Manage a Playwright Chromium browser for recording user actions.

    Launches a visible browser (sync API in background thread), injects
    recording JavaScript, and captures interaction events.
    """

    def __init__(self) -> None:
        self._pw: Any = None
        self._browser: Any = None
        self._context: Any = None
        self._page: Any = None
        self._ws_manager: WebSocketManager | None = None
        self._steps: list[dict[str, Any]] = []
        self._thread: threading.Thread | None = None
        self._ready_event: threading.Event = threading.Event()
        self._stop_event: threading.Event = threading.Event()
        self._main_loop: asyncio.AbstractEventLoop | None = None
        self._error: Exception | None = None

    async def start(self, url: str, ws_manager: WebSocketManager) -> None:
        """Launch Playwright browser in a background thread and begin recording."""
        self._ws_manager = ws_manager
        self._steps = []
        self._error = None
        self._ready_event.clear()
        self._stop_event.clear()
        self._main_loop = asyncio.get_event_loop()

        self._thread = threading.Thread(
            target=self._run_browser,
            args=(url,),
            daemon=True,
        )
        self._thread.start()

        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, self._ready_event.wait, 30)

        if self._error:
            raise self._error

    def _run_browser(self, url: str) -> None:
        """Run Playwright sync API in a background thread."""
        try:
            self._pw = sync_playwright().start()
            self._browser = self._pw.chromium.launch(
                headless=False,
                args=["--start-maximized"],
            )
            self._context = self._browser.new_context(
                viewport={"width": 1920, "height": 1080},
                locale="zh-CN",
            )
            self._page = self._context.new_page()

            # Expose callback FIRST, before navigation
            self._page.expose_function("utpRecordAction", self._on_action_sync)

            # Navigate to target
            self._page.goto(url, wait_until="domcontentloaded")

            # Inject recording JS AFTER page loads (ensures listeners attach correctly)
            self._page.evaluate(RECORDING_JS)

            # Capture navigations
            def _on_frame_navigated(frame: Any) -> None:
                if frame == self._page:
                    self._on_navigate_sync(frame)

            self._page.on("framenavigated", _on_frame_navigated)

            self._ready_event.set()

            # Keep thread alive until stop is requested
            while not self._stop_event.is_set():
                self._stop_event.wait(0.5)

            # Clean up in the SAME thread that created these objects
            self._page = None
            if self._context:
                self._context.close()
                self._context = None
            if self._browser:
                self._browser.close()
                self._browser = None
            if self._pw:
                self._pw.stop()
                self._pw = None

        except Exception as exc:
            traceback.print_exc()
            self._error = exc
            self._ready_event.set()

    def _broadcast(self, data: dict[str, Any]) -> None:
        """Thread-safe broadcast to WebSocket clients via the main event loop."""
        if self._ws_manager and self._main_loop:
            asyncio.run_coroutine_threadsafe(
                self._ws_manager.broadcast("step_recorded", data),
                self._main_loop,
            )

    def _on_action_sync(self, json_str: str) -> None:
        """Called by injected JS when user interacts with the page."""
        event: dict[str, Any] = json.loads(json_str)
        action = event.get("action", "click")
        selector: str = event.get("selector", "")
        value: str = event.get("value", "")

        self._steps.append({"action": action, "selector": selector, "value": value})
        self._broadcast({
            "action": action,
            "selector": selector,
            "value": value,
            "index": len(self._steps),
        })

    def _on_navigate_sync(self, page: Any) -> None:
        """Capture page navigations after user interaction, re-inject JS."""
        url: str = page.url
        if len(self._steps) == 0:
            return

        self._steps.append({"action": "navigate", "selector": url, "value": ""})
        self._broadcast({
            "action": "navigate",
            "selector": url,
            "value": "",
            "index": len(self._steps),
        })
        # Re-inject JS after navigation so listeners stay active
        with contextlib.suppress(Exception):
            page.evaluate(RECORDING_JS)

    async def stop(self) -> list[dict[str, Any]]:
        """Signal background thread to stop, wait for cleanup, return captured steps."""
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, self._thread.join, 10)
        return list(self._steps)

    def stop_sync(self) -> list[dict[str, Any]]:
        """Synchronous stop for testing when browser was never launched."""
        self._steps.clear()
        return []

    async def get_steps(self) -> list[dict[str, Any]]:
        """Return captured steps so far."""
        return list(self._steps)

    def get_steps_sync(self) -> list[dict[str, Any]]:
        """Return captured steps (sync, for testing)."""
        return list(self._steps)
