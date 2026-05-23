from __future__ import annotations

import httpx
import pytest
import respx

from app.executor.api.http_executor import HttpExecutor
from app.executor.common.context import ExecutionContext
from app.executor.common.loader import RequestDef


class TestHttpExecutor:
    @pytest.mark.asyncio
    async def test_get_request_returns_status_code_and_body(self) -> None:
        with respx.mock as mock:
            mock.get("https://example.com/api/users").respond(
                status_code=200,
                json={"data": [{"id": 1, "name": "Alice"}]},
            )

            executor = HttpExecutor()
            request_def = RequestDef(
                method="GET",
                url="https://example.com/api/users",
            )
            context = ExecutionContext()

            try:
                result = await executor.execute(request_def, context)

                assert result["status_code"] == 200
                assert result["body"] == {"data": [{"id": 1, "name": "Alice"}]}
                assert result["request_method"] == "GET"
                assert result["request_url"] == "https://example.com/api/users"
                assert "elapsed_ms" in result
                assert isinstance(result["elapsed_ms"], float)
                assert "headers" in result
            finally:
                await executor.close()

    @pytest.mark.asyncio
    async def test_post_with_json_body(self) -> None:
        with respx.mock as mock:
            mock.post("https://example.com/api/login").respond(
                status_code=200,
                json={"token": "secret123"},
            )

            executor = HttpExecutor()
            request_def = RequestDef(
                method="POST",
                url="https://example.com/api/login",
                json={"username": "admin", "password": "123456"},
            )
            context = ExecutionContext()

            try:
                result = await executor.execute(request_def, context)

                assert result["status_code"] == 200
                assert result["body"] == {"token": "secret123"}
                assert result["request_method"] == "POST"
            finally:
                await executor.close()

    @pytest.mark.asyncio
    async def test_timeout_handling(self) -> None:
        with respx.mock as mock:
            mock.get("https://slow.example.com/api").mock(
                side_effect=httpx.TimeoutException("timeout")
            )

            executor = HttpExecutor()
            request_def = RequestDef(
                method="GET",
                url="https://slow.example.com/api",
            )
            context = ExecutionContext()

            try:
                with pytest.raises(httpx.RequestError):
                    await executor.execute(request_def, context)
            finally:
                await executor.close()

    @pytest.mark.asyncio
    async def test_network_error_handling(self) -> None:
        with respx.mock as mock:
            mock.get("https://down.example.com/api").mock(
                side_effect=httpx.ConnectError("connection refused")
            )

            executor = HttpExecutor()
            request_def = RequestDef(
                method="GET",
                url="https://down.example.com/api",
            )
            context = ExecutionContext()

            try:
                with pytest.raises(httpx.RequestError):
                    await executor.execute(request_def, context)
            finally:
                await executor.close()

    @pytest.mark.asyncio
    async def test_variable_resolution_in_request(self) -> None:
        with respx.mock as mock:
            mock.get("https://example.com/api/users/42").respond(
                status_code=200,
                json={"id": 42},
            )

            executor = HttpExecutor()
            request_def = RequestDef(
                method="GET",
                url="${env.BASE_URL}/api/users/${userId}",
                headers={"Authorization": "Bearer ${token}"},
            )
            context = ExecutionContext(
                env_vars={"BASE_URL": "https://example.com"},
                step_vars={"userId": "42", "token": "my-token"},
            )

            try:
                result = await executor.execute(request_def, context)

                assert result["status_code"] == 200
                assert result["body"] == {"id": 42}
            finally:
                await executor.close()
