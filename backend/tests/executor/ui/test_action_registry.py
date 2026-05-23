from __future__ import annotations

from unittest.mock import MagicMock

import pytest
from playwright.async_api import Page

from app.executor.ui.action_registry import (
    get_action,
    register,
    resolve_selector,
)


def _make_mock_page() -> Page:
    """Create a mock Page that returns mock Locators from selector methods."""
    page = MagicMock(spec=Page)
    page.get_by_text.return_value = MagicMock()
    page.locator.return_value = MagicMock()
    page.get_by_role.return_value = MagicMock()
    return page


class TestActionRegistry:
    """Tests for action registration, lookup, and selector resolution."""

    def test_register_and_get_action_round_trip(self) -> None:
        """register() decorator makes action retrievable via get_action()."""

        @register("my_test_action")
        async def my_test_action(page: Page, **kwargs: object) -> dict[str, object]:
            return {"status": "passed", "message": "ok"}

        action = get_action("my_test_action")
        assert action is my_test_action

    def test_get_action_unknown_raises_value_error(self) -> None:
        """get_action() raises ValueError for unregistered action names."""
        with pytest.raises(ValueError, match="Unknown UI action"):
            get_action("nonexistent_action")

    def test_resolve_selector_text(self) -> None:
        """text= prefix resolves to page.get_by_text()."""
        page = _make_mock_page()
        locator = resolve_selector(page, "text=Submit")
        page.get_by_text.assert_called_once_with("Submit")  # type: ignore[attr-defined]
        assert locator is not None

    def test_resolve_selector_css(self) -> None:
        """css= prefix resolves to page.locator(css)."""
        page = _make_mock_page()
        locator = resolve_selector(page, "css=.my-class")
        page.locator.assert_called_once_with(".my-class")  # type: ignore[attr-defined]
        assert locator is not None

    def test_resolve_selector_xpath(self) -> None:
        """xpath= prefix resolves to page.locator(xpath=...)."""
        page = _make_mock_page()
        locator = resolve_selector(page, "xpath=//div[@id='main']")
        page.locator.assert_called_once_with("xpath=//div[@id='main']")  # type: ignore[attr-defined]
        assert locator is not None

    def test_resolve_selector_role(self) -> None:
        """role= prefix resolves to page.get_by_role()."""
        page = _make_mock_page()
        locator = resolve_selector(page, "role=button[name='Click']")
        page.get_by_role.assert_called_once_with("button", name="Click")  # type: ignore[attr-defined]
        assert locator is not None

    def test_resolve_selector_default_css(self) -> None:
        """No prefix defaults to CSS selector via page.locator()."""
        page = _make_mock_page()
        locator = resolve_selector(page, "#my-id")
        page.locator.assert_called_once_with("#my-id")  # type: ignore[attr-defined]
        assert locator is not None

    def test_builtin_actions_registered(self) -> None:
        """Verify at least 3 core built-in actions exist by name."""
        builtins = ["navigate", "click", "fill"]
        for name in builtins:
            action = get_action(name)
            assert callable(action), f"{name} action should be callable"
