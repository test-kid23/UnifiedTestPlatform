from __future__ import annotations

from typing import Any

from app.executor.api.extractors import ResponseExtractor


class TestResponseExtractor:
    def test_jsonpath_extraction(self) -> None:
        response: dict[str, Any] = {
            "status_code": 200,
            "headers": {"Content-Type": "application/json"},
            "body": {"code": 0, "data": {"token": "abc123", "user": {"id": 1}}},
        }
        rules: list[dict[str, object]] = [
            {"name": "token", "jsonpath": "$.data.token"},
        ]

        result = ResponseExtractor.extract(response, rules)

        assert result == {"token": "abc123"}

    def test_header_extraction(self) -> None:
        response: dict[str, Any] = {
            "status_code": 201,
            "headers": {"Content-Type": "application/json", "X-Request-Id": "req-456"},
            "body": {},
        }
        rules: list[dict[str, object]] = [
            {"name": "request_id", "header": "X-Request-Id"},
        ]

        result = ResponseExtractor.extract(response, rules)

        assert result == {"request_id": "req-456"}

    def test_regex_extraction(self) -> None:
        response: dict[str, Any] = {
            "status_code": 200,
            "headers": {},
            "body": "Error code: 5001, message: timeout",
        }
        rules: list[dict[str, object]] = [
            {"name": "error_code", "regex": r"Error code:\s*(\d+)"},
        ]

        result = ResponseExtractor.extract(response, rules)

        assert result == {"error_code": "5001"}

    def test_multiple_rules(self) -> None:
        response: dict[str, Any] = {
            "status_code": 200,
            "headers": {"Authorization": "Bearer xyz"},
            "body": {"data": {"items": [1, 2, 3]}},
        }
        rules: list[dict[str, object]] = [
            {"name": "token", "jsonpath": "$.data.items"},
            {"name": "auth_header", "header": "Authorization"},
        ]

        result = ResponseExtractor.extract(response, rules)

        assert result["token"] == [1, 2, 3]
        assert result["auth_header"] == "Bearer xyz"

    def test_jsonpath_no_match_skips_variable(self) -> None:
        response: dict[str, Any] = {
            "status_code": 200,
            "headers": {},
            "body": {"data": {}},
        }
        rules: list[dict[str, object]] = [
            {"name": "token", "jsonpath": "$.data.token"},
        ]

        result = ResponseExtractor.extract(response, rules)

        assert result == {}
