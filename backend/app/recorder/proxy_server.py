"""Playwright native browser recorder.

Launches a visible Chromium browser, injects recording JS into every page,
and streams captured user actions to the WebSocket manager for real-time
display in the frontend.
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

from playwright.async_api import async_playwright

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

    Launches a visible browser, injects recording JavaScript into every
    page, and streams captured interaction events via WebSocket.
    """

    def __init__(self) -> None:
        self.playwright: Any = None
        self.browser: Any = None
        self.context: Any = None
        self.page: Any = None
        self._ws_manager: WebSocketManager | None = None
        self._steps: list[dict[str, Any]] = []

    async def start(self, url: str, ws_manager: WebSocketManager) -> None:
        """Launch Playwright browser, navigate to *url*, and begin recording.

        Args:
            url: The target website URL to open in the browser.
            ws_manager: WebSocket manager for broadcasting captured steps.
        """
        self._ws_manager = ws_manager
        self._steps = []

        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(
            headless=False,
            args=["--start-maximized"],
        )
        self.context = await self.browser.new_context(
            viewport={"width": 1920, "height": 1080},
            locale="zh-CN",
        )
        self.page = await self.context.new_page()

        # Expose a Python callback that the injected JS can call
        await self.page.expose_function("utpRecordAction", self._on_action)

        # Inject recording JS before every page load
        await self.page.add_init_script(RECORDING_JS)

        await self.page.goto(url, wait_until="domcontentloaded")

        # Capture subsequent navigations (skip the initial one)
        self.page.on(
            "framenavigated",
            lambda frame: self._on_navigate(frame) if frame == self.page else None,
        )

    async def _on_action(self, json_str: str) -> None:
        """Called by injected JS when the user interacts with the page.

        Parses the JSON event, appends it to the internal step list, and
        broadcasts it to connected WebSocket clients.
        """
        event: dict[str, Any] = json.loads(json_str)
        action = event.get("action", "click")
        selector: str = event.get("selector", "")
        value: str = event.get("value", "")

        self._steps.append({"action": action, "selector": selector, "value": value})

        if self._ws_manager:
            await self._ws_manager.broadcast(
                "step_recorded",
                {
                    "action": action,
                    "selector": selector,
                    "value": value,
                    "index": len(self._steps),
                },
            )

    async def _on_navigate(self, page: Any) -> None:
        """Capture page navigations that occur after user interaction.

        The initial navigation triggered by ``start()`` is skipped because
        ``_steps`` is empty at that point.
        """
        url: str = page.url
        if len(self._steps) == 0:
            return  # skip initial page load

        self._steps.append({"action": "navigate", "selector": url, "value": ""})
        if self._ws_manager:
            await self._ws_manager.broadcast(
                "step_recorded",
                {
                    "action": "navigate",
                    "selector": url,
                    "value": "",
                    "index": len(self._steps),
                },
            )

    async def stop(self) -> list[dict[str, Any]]:
        """Close the browser and return all captured steps."""
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
        return list(self._steps)

    def stop_sync(self) -> list[dict[str, Any]]:
        """Synchronous no-op stop for testing when browser was never launched."""
        self._steps.clear()
        return []

    async def get_steps(self) -> list[dict[str, Any]]:
        """Return captured steps so far (async, for API use)."""
        return list(self._steps)

    def get_steps_sync(self) -> list[dict[str, Any]]:
        """Return captured steps (sync, for testing)."""
        return list(self._steps)
