"""Response variable extraction — registry pattern, consistent with validators and action_registry.

Each extraction strategy is registered via @register("name") and can be extended
without modifying the core extraction logic.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any, cast

from jsonpath_ng import parse as jsonpath_parse  # type: ignore[import-untyped]

# ─── Registry ──────────────────────────────────────────────

ExtractorFn = Callable[[dict[str, Any], str], object | None]
_registry: dict[str, ExtractorFn] = {}


def register(name: str):
    """Decorator: register an extraction strategy."""

    def decorator(fn: ExtractorFn) -> ExtractorFn:
        _registry[name] = fn
        return fn

    return decorator


def get_extractor(name: str) -> ExtractorFn:
    return _registry.get(name, _unknown_extractor)


# ─── Built-in extractors ───────────────────────────────────


@register("jsonpath")
def _extract_jsonpath(response: dict[str, Any], expression: str) -> object | None:
    body = response.get("body")
    if body is None:
        return None
    try:
        jsonpath_expr = jsonpath_parse(expression)
    except Exception:
        return None
    matches = jsonpath_expr.find(body)
    if not matches:
        return None
    return cast(object, matches[0].value)


@register("header")
def _extract_header(response: dict[str, Any], header_name: str) -> object | None:
    headers: dict[str, str] = response.get("headers", {})
    lower_name = header_name.lower()
    for key, value in headers.items():
        if key.lower() == lower_name:
            return value
    return None


@register("regex")
def _extract_regex(response: dict[str, Any], pattern: str) -> str | None:
    body = response.get("body")
    if body is None:
        return None
    body_str = str(body)
    match = re.search(pattern, body_str)
    if not match:
        return None
    return str(match.group(1))


def _unknown_extractor(response: dict[str, Any], expression: str) -> None:
    return None


# ─── Public API ────────────────────────────────────────────


class ResponseExtractor:
    """Extracts variables from HTTP responses using registered strategies."""

    @staticmethod
    def extract(
        response: dict[str, Any], extract_rules: list[dict[str, object]]
    ) -> dict[str, object]:
        """Extract from an HTTP response dict (legacy API)."""
        return ResponseExtractor.extract_from(
            {"body": response.get("body"), "headers": response.get("headers")},
            extract_rules,
        )

    @staticmethod
    def extract_from(
        data: dict[str, Any], extract_rules: list[dict[str, object]]
    ) -> dict[str, object]:
        """Extract variables from an arbitrary data dict using registered strategies."""
        result: dict[str, object] = {}

        for rule in extract_rules:
            name = str(rule.get("name", ""))
            if not name:
                continue

            # Find which strategy this rule uses
            strategy_name = next(
                (k for k in _registry if k in rule), None
            )
            if strategy_name is None:
                continue

            extractor = get_extractor(strategy_name)
            value = extractor(data, str(rule[strategy_name]))

            if value is not None:
                result[name] = value

        return result
