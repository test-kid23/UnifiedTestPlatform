"""Playwright native browser recorder.

Launches a visible Chromium browser, injects recording JS into every page,
and streams captured user actions to the WebSocket manager for real-time
display in the frontend.

Uses Playwright's sync API inside a background thread to avoid Windows
asyncio subprocess issues with SelectorEventLoop.
"""

from __future__ import annotations

import asyncio
import json
import threading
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
        sel = el.tagName.toLowerCase() + '.' + el.className.split(' ')[0];
    } else if (el.getAttribute('data-testid')) {
        sel = '[data-testid="' + el.getAttribute('data-testid') + '"]';
    }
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

document.addEventListener('submit', function(e) {
    _utpSend('submit', e.target.tagName.toLowerCase(), null);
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
        self._ready: threading.Event = threading.Event()
        self._stop_requested: threading.Event = threading.Event()
        self._main_loop: asyncio.AbstractEventLoop | None = None

    async def start(self, url: str, ws_manager: WebSocketManager) -> None:
        """Launch Playwright browser in a background thread and begin recording."""
        self._ws_manager = ws_manager
        self._steps = []
        self._ready.clear()
        self._stop_requested.clear()
        self._main_loop = asyncio.get_event_loop()  # capture FastAPI's loop

        self._thread = threading.Thread(
            target=self._run_browser,
            args=(url,),
            daemon=True,
        )
        self._thread.start()

        # Wait for browser to be ready (max 30s)
        await asyncio.get_event_loop().run_in_executor(None, self._ready.wait, 30)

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

            # Expose Python callback for injected JS
            self._page.expose_function("utpRecordAction", self._on_action_sync)

            # Inject recording JS
            self._page.add_init_script(RECORDING_JS)

            self._page.goto(url, wait_until="domcontentloaded")

            # Capture navigations
            def _on_frame_navigated(frame: Any) -> None:
                if frame == self._page:
                    self._on_navigate_sync(frame)

            self._page.on("framenavigated", _on_frame_navigated)

            self._ready.set()

            # Keep the thread alive until stop is requested
            while not self._stop_requested.is_set():
                self._stop_requested.wait(0.5)

        except Exception:
            self._ready.set()  # Don't hang the main thread on error
            raise

    def _broadcast(self, data: dict[str, Any]) -> None:
        """Thread-safe broadcast to WebSocket clients via the main event loop."""
        if self._ws_manager and self._main_loop:
            asyncio.run_coroutine_threadsafe(
                self._ws_manager.broadcast("step_recorded", data),
                self._main_loop,
            )

    def _on_action_sync(self, json_str: str) -> None:
        """Called by injected JS (runs in Playwright's thread)."""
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
        """Capture page navigations that occur after user interaction."""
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

    async def stop(self) -> list[dict[str, Any]]:
        """Close the browser and return all captured steps."""
        self._stop_requested.set()
        if self._browser:
            self._browser.close()  # sync, OK to call from any thread
        if self._pw:
            self._pw.stop()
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
