from __future__ import annotations

from typing import Any

from playwright.async_api import (
    Browser,
    BrowserContext,
    Playwright,
    async_playwright,
)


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
        """Launch the Playwright browser. Must be called before create_context()."""
        self._playwright = await async_playwright().start()
        browser_launcher = getattr(self._playwright, browser_type)
        self._browser = await browser_launcher.launch(headless=headless)

    async def create_context(self, **kwargs: Any) -> BrowserContext:
        """Create a new isolated BrowserContext. Requires start() first."""
        if self._browser is None:
            raise RuntimeError("BrowserPool not started. Call start() first.")
        return await self._browser.new_context(**kwargs)

    async def stop(self) -> None:
        """Close the browser and stop Playwright. Cleans up all resources."""
        if self._browser is not None:
            await self._browser.close()
            self._browser = None
        if self._playwright is not None:
            await self._playwright.stop()
            self._playwright = None
