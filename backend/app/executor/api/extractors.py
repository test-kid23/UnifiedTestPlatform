from __future__ import annotations

import re
from typing import Any, cast

from jsonpath_ng import parse as jsonpath_parse  # type: ignore[import-untyped]


class ResponseExtractor:
    """Extracts variables from an HTTP response using jsonpath, header, or regex rules.

    Each rule is a dict with at least a "name" key and one of:
      - "jsonpath": JSONPath expression evaluated against response body
      - "header": header name to look up in response headers
      - "regex":  regex pattern with a capture group applied to string body

    If a rule matches nothing, the variable is silently skipped.
    """

    @staticmethod
    def extract(
        response: dict[str, Any], extract_rules: list[dict[str, object]]
    ) -> dict[str, object]:
        """Extract variables from the response according to the given rules.

        Args:
            response: Dict with keys "status_code", "headers", "body".
            extract_rules: List of extraction rule dicts.

        Returns:
            Dict mapping variable names to their extracted values.
        """
        result: dict[str, object] = {}

        for rule in extract_rules:
            name = str(rule.get("name", ""))

            if "jsonpath" in rule:
                value = _extract_jsonpath(response, str(rule["jsonpath"]))
            elif "header" in rule:
                value = _extract_header(response, str(rule["header"]))
            elif "regex" in rule:
                value = _extract_regex(response, str(rule["regex"]))
            else:
                continue

            if value is not None:
                result[name] = value

        return result


def _extract_jsonpath(response: dict[str, Any], expression: str) -> object | None:
    """Extract a value from the response body using a JSONPath expression."""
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


def _extract_header(response: dict[str, Any], header_name: str) -> object | None:
    """Extract a value from response headers by header name (case-insensitive)."""
    headers: dict[str, str] = response.get("headers", {})
    # Case-insensitive header lookup
    lower_name = header_name.lower()
    for key, value in headers.items():
        if key.lower() == lower_name:
            return value
    return None


def _extract_regex(response: dict[str, Any], pattern: str) -> str | None:
    """Extract the first capture group from a string body using regex."""
    body = response.get("body")
    if body is None:
        return None
    body_str = str(body)
    match = re.search(pattern, body_str)
    if not match:
        return None
    return str(match.group(1))
