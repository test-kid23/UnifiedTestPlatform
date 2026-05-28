from __future__ import annotations

import time
from typing import Any

import httpx

from app.executor.api.request_builder import RequestBuilder
from app.executor.common.context import ExecutionContext
from app.executor.common.loader import RequestDef


class HttpExecutor:
    """HTTP executor with httpx.AsyncClient connection pool management.

    Maintains a single shared AsyncClient instance with HTTP/2 support,
    connection pooling, and configurable timeouts. Reuses the client
    across multiple requests for efficiency.
    """

    def __init__(self) -> None:
        self._client: httpx.AsyncClient | None = None

    async def get_client(self) -> httpx.AsyncClient:
        """Return (or lazily create) the shared AsyncClient."""
        if self._client is None:
            self._client = httpx.AsyncClient(
                timeout=httpx.Timeout(30.0),
                verify=False,  # Support self-signed certificates for internal HTTPS
                limits=httpx.Limits(
                    max_connections=100,
                    max_keepalive_connections=20,
                ),
            )
        return self._client

    async def execute(
        self, request_def: RequestDef, context: ExecutionContext,
        resolved_kwargs: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Execute an HTTP request based on the request definition and context.

        Variables in the RequestDef are resolved via the ExecutionContext.
        If resolved_kwargs is provided (from a prior RequestBuilder.build() call),
        it is used directly, avoiding a redundant second resolution.

        Returns a dict with status_code, headers, body, elapsed_ms,
        request_method, and request_url.

        Raises httpx.RequestError for network/timeout errors.
        """
        kwargs = (
            resolved_kwargs if resolved_kwargs is not None
            else RequestBuilder.build(request_def, context)
        )
        method = kwargs.pop("method")
        url = kwargs.pop("url")
        headers = kwargs.pop("headers")

        client = await self.get_client()

        start = time.perf_counter()
        response = await client.request(method, url, headers=headers, **kwargs)
        elapsed_ms = (time.perf_counter() - start) * 1000.0

        return {
            "status_code": response.status_code,
            "headers": dict(response.headers),
            "body": response.json() if _is_json_response(response) else response.text,
            "elapsed_ms": elapsed_ms,
            "request_method": method,
            "request_url": url,
        }

    async def close(self) -> None:
        """Close the underlying httpx client and release connections."""
        if self._client is not None:
            await self._client.aclose()
            self._client = None


def _is_json_response(response: httpx.Response) -> bool:
    """Check if the response has a JSON content type."""
    content_type = response.headers.get("content-type", "")
    return "application/json" in content_type
