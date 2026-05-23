from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass

ValidatorFn = Callable[..., "ValidationResult"]


@dataclass(frozen=True)
class ValidationResult:
    passed: bool
    message: str


_registry: dict[str, ValidatorFn] = {}


def register(name: str) -> Callable[[ValidatorFn], ValidatorFn]:
    """Decorator to register a validator function under a given name."""

    def decorator(fn: ValidatorFn) -> ValidatorFn:
        _registry[name] = fn
        return fn

    return decorator


def get_validator(name: str) -> ValidatorFn:
    """Retrieve a registered validator by name.

    Raises ValueError if the name is not registered.
    """
    if name not in _registry:
        raise ValueError(f"Unknown validator: {name}")
    return _registry[name]


def run_validator(name: str, *args: object) -> ValidationResult:
    """Look up and execute a validator by name with the given positional arguments."""
    validator = get_validator(name)
    return validator(*args)


# ---------------------------------------------------------------------------
# Built-in validators
# ---------------------------------------------------------------------------


@register("eq")
def _eq(actual: object, expected: object) -> ValidationResult:
    if actual == expected:
        return ValidationResult(passed=True, message=f"Values are equal: {actual!r}")
    return ValidationResult(
        passed=False,
        message=f"Values are not equal: expected {expected!r}, got {actual!r}",
    )


@register("contains")
def _contains(text: object, substring: object) -> ValidationResult:
    text_str = str(text)
    sub_str = str(substring)
    if sub_str in text_str:
        return ValidationResult(
            passed=True, message=f"Text contains '{sub_str}'"
        )
    return ValidationResult(
        passed=False,
        message=f"Text does not contain '{sub_str}'",
    )


@register("regex")
def _regex(value: object, pattern: object) -> ValidationResult:
    value_str = str(value)
    pattern_str = str(pattern)
    if re.search(pattern_str, value_str):
        return ValidationResult(
            passed=True, message=f"Pattern '{pattern_str}' matched"
        )
    return ValidationResult(
        passed=False,
        message=f"Pattern '{pattern_str}' did not match value: {value_str}",
    )


@register("status_code")
def _status_code(actual: object, expected: object) -> ValidationResult:
    try:
        actual_int = int(str(actual))
        expected_int = int(str(expected))
    except (ValueError, TypeError):
        return ValidationResult(
            passed=False,
            message=f"Cannot compare status codes: {actual!r} vs {expected!r}",
        )
    if actual_int == expected_int:
        return ValidationResult(
            passed=True, message=f"Status code is {actual_int}"
        )
    return ValidationResult(
        passed=False,
        message=f"Status code mismatch: expected {expected_int}, got {actual_int}",
    )


@register("jsonpath_eq")
def _jsonpath_eq(data: object, expression: object, expected: object) -> ValidationResult:
    try:
        from jsonpath_ng import parse as jsonpath_parse  # type: ignore[import-untyped]
        from jsonpath_ng.exceptions import JsonPathParserError  # type: ignore[import-untyped]
    except ImportError:
        return ValidationResult(
            passed=False, message="jsonpath_ng is not installed"
        )

    expr_str = str(expression)
    try:
        jsonpath_expr = jsonpath_parse(expr_str)
    except JsonPathParserError as e:
        return ValidationResult(
            passed=False, message=f"Invalid JSONPath expression: {expr_str}: {e}"
        )

    matches = jsonpath_expr.find(data)
    if not matches:
        return ValidationResult(
            passed=False,
            message=f"JSONPath '{expr_str}' matched nothing",
        )

    actual_value = matches[0].value
    if actual_value == expected:
        return ValidationResult(
            passed=True,
            message=f"JSONPath '{expr_str}' matches expected value: {expected!r}",
        )
    return ValidationResult(
        passed=False,
        message=f"JSONPath '{expr_str}' value {actual_value!r} != expected {expected!r}",
    )
