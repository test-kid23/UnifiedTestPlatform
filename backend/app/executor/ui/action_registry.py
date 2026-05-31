from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import Any

from playwright.async_api import Locator, Page

_registry: dict[str, Callable[..., Any]] = {}


def register(name: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Decorator that registers an async action function under the given name."""

    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        _registry[name] = func
        return func

    return decorator


def get_action(name: str) -> Callable[..., Any]:
    """Retrieve a registered action by name. Raises ValueError if unknown."""
    if name not in _registry:
        raise ValueError(f"Unknown UI action: {name}")
    return _registry[name]


def resolve_selector(page: Page, selector: str) -> Locator:
    """Parse selector prefix and return the appropriate Playwright Locator.

    Supported formats:
        text=<text>  → page.get_by_text()
        css=<sel>    → page.locator()
        xpath=<expr> → page.locator(xpath=<expr>)
        role=<spec>  → page.get_by_role()  (format: role=button[name='Click'])
        <default>    → page.locator() (CSS)
    """
    if selector.startswith("text="):
        return page.get_by_text(selector[5:])
    if selector.startswith("css="):
        return page.locator(selector[4:])
    if selector.startswith("xpath="):
        return page.locator(f"xpath={selector[6:]}")
    if selector.startswith("role="):
        role_spec = selector[5:]
        # Parse role=button[name='Click'] format
        bracket_idx = role_spec.find("[")
        if bracket_idx != -1:
            role_name = role_spec[:bracket_idx]
            rest = role_spec[bracket_idx:]
            kwargs: dict[str, str] = {}
            # Parse key='value' or key="value" pairs
            import re

            for match in re.finditer(r"(\w+)=(['\"])(.*?)\2", rest):
                kwargs[match.group(1)] = match.group(3)
            return page.get_by_role(role_name, **kwargs)  # type: ignore[arg-type]
        return page.get_by_role(role_spec)  # type: ignore[arg-type]
    # Default: CSS selector
    return page.locator(selector)


# ── Built-in Actions ──────────────────────────────────────────────────────────


@register("navigate")
async def action_navigate(page: Page, **kwargs: object) -> dict[str, object]:
    """Navigate to a URL."""
    url = str(kwargs["url"])
    await page.goto(url)
    return {"status": "passed", "message": f"Navigated to {url}"}


@register("click")
async def action_click(page: Page, **kwargs: object) -> dict[str, object]:
    """Click an element matched by selector."""
    selector = str(kwargs["selector"])
    locator = resolve_selector(page, selector)
    await locator.click()
    return {"status": "passed", "message": f"Clicked {selector}"}


@register("dblclick")
async def action_dblclick(page: Page, **kwargs: object) -> dict[str, object]:
    """Double-click an element."""
    selector = str(kwargs["selector"])
    locator = resolve_selector(page, selector)
    await locator.dblclick()
    return {"status": "passed", "message": f"Double-clicked {selector}"}


@register("fill")
async def action_fill(page: Page, **kwargs: object) -> dict[str, object]:
    """Fill an input field with text."""
    selector = str(kwargs["selector"])
    value = str(kwargs["value"])
    locator = resolve_selector(page, selector)
    await locator.fill(value)
    return {"status": "passed", "message": f"Filled {selector} with '{value}'"}


@register("select_option")
async def action_select_option(page: Page, **kwargs: object) -> dict[str, object]:
    """Select an option in a <select> element."""
    selector = str(kwargs["selector"])
    value = kwargs["value"]
    locator = resolve_selector(page, selector)
    if isinstance(value, list):
        await locator.select_option([str(v) for v in value])
    else:
        await locator.select_option(str(value))
    return {"status": "passed", "message": f"Selected option in {selector}"}


@register("hover")
async def action_hover(page: Page, **kwargs: object) -> dict[str, object]:
    """Hover over an element."""
    selector = str(kwargs["selector"])
    locator = resolve_selector(page, selector)
    await locator.hover()
    return {"status": "passed", "message": f"Hovered over {selector}"}


@register("press")
async def action_press(page: Page, **kwargs: object) -> dict[str, object]:
    """Press a key on the keyboard (page-level)."""
    key = str(kwargs["key"])
    await page.keyboard.press(key)
    return {"status": "passed", "message": f"Pressed key '{key}'"}


@register("type")
async def action_type(page: Page, **kwargs: object) -> dict[str, object]:
    """Type text character by character into a focused element."""
    text = str(kwargs["text"])
    await page.keyboard.type(text)
    return {"status": "passed", "message": f"Typed '{text}'"}


@register("upload_file")
async def action_upload_file(page: Page, **kwargs: object) -> dict[str, object]:
    """Upload files to a file input element."""
    selector = str(kwargs["selector"])
    file_paths = kwargs["file_paths"]
    locator = resolve_selector(page, selector)
    if isinstance(file_paths, list):
        await locator.set_input_files([str(p) for p in file_paths])
    else:
        await locator.set_input_files(str(file_paths))
    return {"status": "passed", "message": f"Uploaded files to {selector}"}


@register("scroll_to")
async def action_scroll_to(page: Page, **kwargs: object) -> dict[str, object]:
    """Scroll an element into view."""
    selector = str(kwargs["selector"])
    locator = resolve_selector(page, selector)
    await locator.scroll_into_view_if_needed()
    return {"status": "passed", "message": f"Scrolled to {selector}"}


@register("wait_for_selector")
async def action_wait_for_selector(page: Page, **kwargs: object) -> dict[str, object]:
    """Wait for a selector to appear in the DOM."""
    selector = str(kwargs["selector"])
    timeout = float(kwargs.get("timeout", 30000))  # type: ignore[arg-type]
    locator = resolve_selector(page, selector)
    await locator.first.wait_for(timeout=timeout)
    return {"status": "passed", "message": f"Selector {selector} appeared"}


@register("wait_for_timeout")
async def action_wait_for_timeout(page: Page, **kwargs: object) -> dict[str, object]:
    """Wait for a specified duration in milliseconds."""
    ms = float(kwargs["ms"])  # type: ignore[arg-type]
    await asyncio.sleep(ms / 1000.0)
    return {"status": "passed", "message": f"Waited for {ms}ms"}


@register("screenshot")
async def action_screenshot(page: Page, **kwargs: object) -> dict[str, object]:
    """Take a screenshot and return it as a base64-encoded string."""
    import base64

    full_page = bool(kwargs.get("full_page", False))
    screenshot_bytes = await page.screenshot(full_page=full_page)
    encoded = base64.b64encode(screenshot_bytes).decode("utf-8")
    return {"status": "passed", "message": "Screenshot taken", "screenshot": encoded}


@register("execute_script")
async def action_execute_script(page: Page, **kwargs: object) -> dict[str, object]:
    """Execute JavaScript in the page context."""
    script = str(kwargs["script"])
    result = await page.evaluate(script)
    return {"status": "passed", "message": "Script executed", "result": result}


# ── Assertion Actions ─────────────────────────────────────────────────────────


@register("assert_visible")
async def action_assert_visible(page: Page, **kwargs: object) -> dict[str, object]:
    """Assert an element is visible."""
    selector = str(kwargs["selector"])
    locator = resolve_selector(page, selector)
    await locator.wait_for(state="visible", timeout=float(kwargs.get("timeout", 5000)))  # type: ignore[arg-type]
    return {"status": "passed", "message": f"{selector} is visible"}


@register("assert_hidden")
async def action_assert_hidden(page: Page, **kwargs: object) -> dict[str, object]:
    """Assert an element is hidden."""
    selector = str(kwargs["selector"])
    locator = resolve_selector(page, selector)
    await locator.wait_for(state="hidden", timeout=float(kwargs.get("timeout", 5000)))  # type: ignore[arg-type]
    return {"status": "passed", "message": f"{selector} is hidden"}


@register("assert_text")
async def action_assert_text(page: Page, **kwargs: object) -> dict[str, object]:
    """Assert an element contains the expected text."""
    selector = str(kwargs["selector"])
    expected = str(kwargs["expected"])
    locator = resolve_selector(page, selector)
    actual = await locator.text_content()
    if expected not in (actual or ""):
        return {
            "status": "failed",
            "message": f"Expected text '{expected}' not found in {selector}",
        }
    return {"status": "passed", "message": f"Text '{expected}' found in {selector}"}


@register("assert_value")
async def action_assert_value(page: Page, **kwargs: object) -> dict[str, object]:
    """Assert an input element has the expected value."""
    selector = str(kwargs["selector"])
    expected = str(kwargs["expected"])
    locator = resolve_selector(page, selector)
    actual = await locator.input_value()
    if actual != expected:
        return {
            "status": "failed",
            "message": f"Expected value '{expected}' but got '{actual}' in {selector}",
        }
    return {"status": "passed", "message": f"Value '{expected}' matches {selector}"}


@register("assert_url")
async def action_assert_url(page: Page, **kwargs: object) -> dict[str, object]:
    """Assert the current page URL contains or matches the expected value."""
    expected = str(kwargs["expected"])
    actual = page.url
    if expected not in actual:
        return {
            "status": "failed",
            "message": f"Expected URL to contain '{expected}' but got '{actual}'",
        }
    return {"status": "passed", "message": f"URL contains '{expected}'"}


@register("assert_title")
async def action_assert_title(page: Page, **kwargs: object) -> dict[str, object]:
    """Assert the page title contains or matches the expected value."""
    expected = str(kwargs["expected"])
    actual = await page.title()
    if expected not in actual:
        return {
            "status": "failed",
            "message": f"Expected title to contain '{expected}' but got '{actual}'",
        }
    return {"status": "passed", "message": f"Title contains '{expected}'"}
