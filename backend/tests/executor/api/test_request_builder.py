from __future__ import annotations

from app.executor.api.request_builder import RequestBuilder
from app.executor.common.context import ExecutionContext
from app.executor.common.loader import RequestDef


class TestRequestBuilder:
    def test_url_headers_body_variable_replacement(self) -> None:
        """Test that ${var} placeholders in url, headers, and json body are resolved."""
        request_def = RequestDef(
            method="POST",
            url="${env.BASE_URL}/api/users/${userId}",
            headers={
                "Authorization": "Bearer ${token}",
                "Content-Type": "application/json",
            },
            json={"name": "${userName}", "role": "admin"},
        )
        context = ExecutionContext(
            env_vars={"BASE_URL": "https://api.example.com"},
            case_vars={"userId": "42", "token": "secret123", "userName": "Alice"},
        )

        result = RequestBuilder.build(request_def, context)

        assert result["method"] == "POST"
        assert result["url"] == "https://api.example.com/api/users/42"
        assert result["headers"]["Authorization"] == "Bearer secret123"
        assert result["headers"]["Content-Type"] == "application/json"
        assert result["json"] == {"name": "Alice", "role": "admin"}

    def test_json_body_passed_through_as_dict(self) -> None:
        """Test that JSON body is passed through as-is (httpx handles serialization)."""
        request_def = RequestDef(
            method="POST",
            url="https://api.example.com/items",
            json={"id": 1, "name": "Test Item"},
        )
        context = ExecutionContext()

        result = RequestBuilder.build(request_def, context)

        assert "json" in result
        assert result["json"] == {"id": 1, "name": "Test Item"}

    def test_missing_optional_fields_excluded(self) -> None:
        """Test that params and data are excluded when not provided."""
        request_def = RequestDef(
            method="GET",
            url="https://api.example.com/health",
        )
        context = ExecutionContext()

        result = RequestBuilder.build(request_def, context)

        assert result["method"] == "GET"
        assert result["url"] == "https://api.example.com/health"
        assert "params" not in result
        assert "data" not in result
        assert "json" not in result

    def test_params_included_when_provided(self) -> None:
        """Test that params are included with variable resolution."""
        request_def = RequestDef(
            method="GET",
            url="https://api.example.com/search",
            params={"q": "${keyword}", "page": "1"},
        )
        context = ExecutionContext(case_vars={"keyword": "test"})

        result = RequestBuilder.build(request_def, context)

        assert "params" in result
        assert result["params"] == {"q": "test", "page": "1"}
