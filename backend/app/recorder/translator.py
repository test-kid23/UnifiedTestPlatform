"""Convert recorded Playwright Python actions to YAML test case steps.

Uses regex-based extraction to parse Playwright code lines produced by
the recording proxy, mapping them to the UTP YAML step schema.
"""

from __future__ import annotations

import re
from typing import Any, ClassVar


class ActionTranslator:
    """Convert Playwright Python code lines into YAML step dicts."""

    ACTION_MAP: ClassVar[dict[str, str]] = {
        "page.goto": "navigate",
        "page.click": "click",
        "page.fill": "fill",
        "page.select_option": "select_option",
        "page.press": "press",
        "page.hover": "hover",
        "page.wait_for_selector": "wait_for_selector",
        "page.wait_for_timeout": "wait_for_timeout",
        "page.screenshot": "screenshot",
    }

    _LINE_RE = re.compile(
        r'page\.(\w+)\((.*)\)'
    )

    _ARG_RE = re.compile(
        r"""("[^"\\]*(?:\\.[^"\\]*)*"|'[^'\\]*(?:\\.[^'\\]*)*')""",
        re.VERBOSE,
    )

    _MIN_ARGS_FOR_VALUE = 2

    def translate_line(self, python_line: str) -> dict[str, Any] | None:
        """Parse a single Playwright Python line into a step dict.

        Returns None if the line does not match a known action.
        """
        match = self._LINE_RE.search(python_line)
        if not match:
            return None

        method = f"page.{match.group(1)}"
        if method not in self.ACTION_MAP:
            return None

        args_str = match.group(2)
        args = self._ARG_RE.findall(args_str)
        parsed = [self._strip_quotes(a) for a in args]

        action = self.ACTION_MAP[method]

        selector = parsed[0] if len(parsed) >= 1 else None
        value = parsed[1] if len(parsed) >= self._MIN_ARGS_FOR_VALUE else None

        return {
            "type": "ui",
            "action": action,
            "selector": selector,
            "value": value,
        }

    def generate_yaml(self, steps: list[dict[str, Any]], name: str, base_url: str) -> str:
        """Generate a YAML test case string from recorded steps.

        Ensures each step has type='ui' since the browser recording events
        only carry action/selector/value without a step type.
        """
        import yaml  # type: ignore[import-untyped]

        normalized_steps: list[dict[str, Any]] = []
        for step in steps:
            s = dict(step)
            s.setdefault("type", "ui")
            normalized_steps.append(s)

        doc: dict[str, Any] = {
            "name": name,
            "description": "Playwright recording",
            "type": "ui",
            "base_url": base_url,
            "steps": normalized_steps,
        }

        return str(
            yaml.dump(doc, default_flow_style=False, allow_unicode=True, sort_keys=False)
        )

    @staticmethod
    def _strip_quotes(s: str) -> str:
        """Remove surrounding single or double quotes and unescape content."""
        if (s.startswith('"') and s.endswith('"')) or (s.startswith("'") and s.endswith("'")):
            inner = s[1:-1]
            quote_char = s[0]
            return inner.replace("\\" + quote_char, quote_char)
        return s
