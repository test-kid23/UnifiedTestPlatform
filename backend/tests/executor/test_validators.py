from __future__ import annotations

import pytest

from app.executor.common.validators import (
    ValidationResult,
    get_validator,
    register,
    run_validator,
)


class TestValidators:
    def test_eq_pass(self) -> None:
        result = run_validator("eq", 200, 200)
        assert result.passed is True
        assert "equal" in result.message.lower() or "200" in result.message

    def test_eq_fail(self) -> None:
        result = run_validator("eq", 200, 404)
        assert result.passed is False
        assert "200" in result.message or "404" in result.message

    def test_contains_pass(self) -> None:
        result = run_validator("contains", "hello world", "world")
        assert result.passed is True
        assert "world" in result.message

    def test_contains_fail(self) -> None:
        result = run_validator("contains", "hello world", "xyz")
        assert result.passed is False

    def test_regex_pass(self) -> None:
        result = run_validator("regex", "hello123world", r"\d+")
        assert result.passed is True

    def test_unknown_validator(self) -> None:
        with pytest.raises(ValueError, match="nonexistent"):
            run_validator("nonexistent", 1, 2)

    def test_jsonpath_eq(self) -> None:
        data = {"data": [{"id": 1, "name": "Alice"}, {"id": 2, "name": "Bob"}]}
        result = run_validator("jsonpath_eq", data, "$.data[0].name", "Alice")
        assert result.passed is True

    def test_register_custom_validator(self) -> None:
        @register("always_pass")
        def always_pass(*args: object) -> ValidationResult:
            return ValidationResult(passed=True, message="always pass")

        fn = get_validator("always_pass")
        result = fn(1, 2, 3)
        assert result.passed is True
        assert result.message == "always pass"

    def test_status_code_pass(self) -> None:
        result = run_validator("status_code", 200, 200)
        assert result.passed is True

    def test_status_code_fail(self) -> None:
        result = run_validator("status_code", 200, 404)
        assert result.passed is False
