from __future__ import annotations

import pytest


class TestBrowserPool:
    """Tests for BrowserPool singleton browser + isolated context management."""

    @pytest.mark.asyncio
    async def test_start_and_stop_lifecycle(self) -> None:
        """BrowserPool can start with headless Chromium and stop cleanly."""
        from app.executor.ui.browser_pool import BrowserPool

        pool = BrowserPool()
        await pool.start(headless=True)
        assert pool._browser is not None
        assert pool._playwright is not None

        await pool.stop()
        assert pool._browser is None
        assert pool._playwright is None

    @pytest.mark.asyncio
    async def test_create_context_returns_valid_browser_context(self) -> None:
        """create_context() returns a Playwright BrowserContext that can create pages."""
        from app.executor.ui.browser_pool import BrowserPool

        pool = BrowserPool()
        await pool.start(headless=True)

        context = await pool.create_context()
        assert context is not None

        # Verify we can create a page in the context
        page = await context.new_page()
        assert page is not None
        await page.close()

        await context.close()
        await pool.stop()

    @pytest.mark.asyncio
    async def test_two_contexts_have_isolated_storage(self) -> None:
        """Cookies set in one context are not visible in another context."""
        from app.executor.ui.browser_pool import BrowserPool

        pool = BrowserPool()
        await pool.start(headless=True)

        ctx_a = await pool.create_context()
        ctx_b = await pool.create_context()

        # Set a cookie in context A (need http:// URL for cookie support)
        page_a = await ctx_a.new_page()
        await page_a.route("**/*", lambda route: route.fulfill(body="<html></html>"))
        await page_a.goto("http://example.com")
        await ctx_a.add_cookies([
            {
                "name": "test_cookie",
                "value": "secret_value",
                "domain": "example.com",
                "path": "/",
            }
        ])

        # Context B should not have the cookie
        page_b = await ctx_b.new_page()
        await page_b.route("**/*", lambda route: route.fulfill(body="<html></html>"))
        await page_b.goto("http://example.com")
        cookies_b = await ctx_b.cookies()
        assert len([c for c in cookies_b if c["name"] == "test_cookie"]) == 0

        # Context A should still have it
        cookies_a = await ctx_a.cookies()
        assert len([c for c in cookies_a if c["name"] == "test_cookie"]) == 1

        await page_a.close()
        await page_b.close()
        await ctx_a.close()
        await ctx_b.close()
        await pool.stop()
