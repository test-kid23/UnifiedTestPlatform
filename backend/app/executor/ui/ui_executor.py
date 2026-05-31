from __future__ import annotations

import contextlib
import hashlib
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from playwright.async_api import BrowserContext, Page

from app.core.config import get_settings
from app.executor.common.context import ExecutionContext
from app.executor.ui.action_registry import get_action
from app.executor.ui.browser_pool import BrowserPool


class UiExecutor:
    """Dispatches UI test steps to registered Playwright actions.

    Manages per-case BrowserContext isolation via BrowserPool.
    Each test case gets a fresh context (fresh cookies/storage).
    """

    def __init__(self, browser_pool: BrowserPool) -> None:
        self._pool = browser_pool
        self._context: BrowserContext | None = None
        self._page: Page | None = None

    async def start_case(self) -> None:
        """Create an isolated BrowserContext and page for a new test case."""
        self._context = await self._pool.create_context(
            viewport={"width": 1920, "height": 1080},
            locale="zh-CN",
        )
        self._page = await self._context.new_page()

    async def finish_case(self) -> None:
        """Close the current case's BrowserContext and clean up."""
        if self._context is not None:
            await self._context.close()
            self._context = None
            self._page = None

    async def execute_step(
        self, step: dict[str, Any], context: ExecutionContext
    ) -> dict[str, object]:
        """Execute a single UI step.

        Args:
            step: Dict with at least {"action": "<name>", ...kwargs}
            context: Variable resolution context for ${var} substitution

        Returns:
            Dict with {"status": "passed"/"failed", "message": "...", ...}
        """
        if self._page is None:
            raise RuntimeError("No active case. Call start_case() before executing steps.")

        action_name = str(step["action"])
        action = get_action(action_name)

        # Resolve variables in step kwargs
        resolved_kwargs: dict[str, object] = {}
        for key, value in step.items():
            if key == "action":
                continue
            resolved_kwargs[key] = context.resolve_all(value)

        try:
            return await action(self._page, **resolved_kwargs)  # type: ignore[no-any-return]
        except KeyError as exc:
            raise KeyError(
                f"UI action '{action_name}' is missing required parameter {exc}. "
                f"Provided: {list(resolved_kwargs.keys())}"
            ) from exc

    async def capture_debug_info(self) -> dict[str, str | None]:
        """Capture debugging info (URL, screenshot) from the current page.

        Safe to call even when the page is in an error state — each access
        is independently guarded so one failure doesn't prevent the rest.
        """
        info: dict[str, str | None] = {"url": None, "screenshot_path": None}
        if self._page is None:
            return info
        with contextlib.suppress(Exception):
            info["url"] = self._page.url
        with contextlib.suppress(Exception):
            screenshot_bytes = await self._page.screenshot()
            settings = get_settings()
            screenshots_dir = Path(settings.screenshots_dir)
            screenshots_dir.mkdir(parents=True, exist_ok=True)
            ts = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
            content_hash = hashlib.md5(screenshot_bytes).hexdigest()[:8]  # noqa: S324
            filename = f"ui_error_{ts}_{content_hash}.png"
            filepath = screenshots_dir / filename
            filepath.write_bytes(screenshot_bytes)
            info["screenshot_path"] = str(filepath)
        return info
