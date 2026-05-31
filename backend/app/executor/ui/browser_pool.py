from __future__ import annotations

import asyncio as _asyncio
import contextlib
import sys as _sys
from pathlib import Path
from typing import Any

from playwright.async_api import (
    Browser,
    BrowserContext,
    Playwright,
    async_playwright,
)


def _find_fallback_chromium() -> str | None:
    """Find a usable Chromium binary when headless shell is missing.

    Playwright >= 1.49 defaults to a dedicated headless shell binary for
    headless mode. If that binary was not installed (e.g., due to network
    issues during `playwright install`), we fall back to the full Chromium
    binary which can also run in headless mode.
    """
    base = Path.home() / "AppData/Local/ms-playwright"
    if not base.is_dir():
        return None
    for entry in sorted(base.iterdir(), reverse=True):
        if not entry.is_dir():
            continue
        name = entry.name
        # Only match regular chromium, not headless_shell, firefox, webkit, etc.
        if not name.startswith("chromium-") or "headless" in name:
            continue
        chrome_exe = entry / "chrome-win64" / "chrome.exe"
        if chrome_exe.is_file():
            return str(chrome_exe)
    return None


class BrowserPool:
    """Manages a singleton Browser instance with isolated BrowserContexts.

    Each test case gets its own BrowserContext, which provides isolated
    cookies, localStorage, and sessionStorage. The underlying Browser
    and Playwright instances are shared across all cases.
    """

    def __init__(self) -> None:
        self._playwright: Playwright | None = None
        self._browser: Browser | None = None

    async def start(
        self, browser_type: str = "chromium", headless: bool = True
    ) -> None:
        """Launch the Playwright browser. Must be called before create_context().

        When headless=True and the dedicated headless shell binary is missing,
        automatically falls back to the full Chromium binary (which also
        supports headless mode) rather than failing with a cryptic error.
        """
        # Playwright requires ProactorEventLoop on Windows for subprocess support.
        # Even if main.py sets the policy, some event loops (e.g., created by
        # anyio/starlette BackgroundTasks) may still be SelectorEventLoop.
        # This guard ensures the policy is enforced late, and gives a clear
        # error message if the running loop does not support subprocesses.
        if _sys.platform == "win32":
            _asyncio.set_event_loop_policy(_asyncio.WindowsProactorEventLoopPolicy())
            try:
                loop = _asyncio.get_running_loop()
            except RuntimeError:
                loop = None
            if loop is not None and not isinstance(loop, _asyncio.ProactorEventLoop):
                raise RuntimeError(
                    f"Playwright requires ProactorEventLoop on Windows, "
                    f"but the running event loop is {type(loop).__name__}. "
                    f"Try running uvicorn without --reload: "
                    f"`uvicorn app.main:app --port 8000`"
                )

        self._playwright = await async_playwright().start()
        browser_launcher = getattr(self._playwright, browser_type)

        kwargs: dict[str, Any] = {"headless": headless}
        if headless:
            fallback = _find_fallback_chromium()
            if fallback:
                kwargs["executable_path"] = fallback

        self._browser = await browser_launcher.launch(**kwargs)  # type: ignore[arg-type]

    async def create_context(self, **kwargs: Any) -> BrowserContext:
        """Create a new isolated BrowserContext. Requires start() first.

        Raises RuntimeError if the browser has crashed or been terminated.
        """
        if self._browser is None:
            raise RuntimeError("BrowserPool not started. Call start() first.")
        if not self._browser.is_connected():
            raise RuntimeError(
                "Browser process has crashed or been terminated. "
                "Call stop() then start() to recover."
            )
        return await self._browser.new_context(**kwargs)

    async def stop(self) -> None:
        """Close the browser and stop Playwright. Cleans up all resources."""
        if self._browser is not None:
            with contextlib.suppress(Exception):
                await self._browser.close()
            self._browser = None
        if self._playwright is not None:
            with contextlib.suppress(Exception):
                await self._playwright.stop()
            self._playwright = None
