from __future__ import annotations

from typing import Any, cast

from app.executor.common.context import ExecutionContext
from app.executor.common.loader import RequestDef


class RequestBuilder:
    """Builds httpx request parameters from a RequestDef and ExecutionContext.

    Resolves all ${var} placeholders in the request definition using the
    execution context, and returns a dict suitable for passing to httpx.
    """

    @staticmethod
    def build(request_def: RequestDef, context: ExecutionContext) -> dict[str, Any]:
        """Resolve variables and return httpx-compatible request kwargs.

        Returns a dict with keys: method, url, headers (always present),
        plus json, params, data when those fields are not None in the RequestDef.
        """
        result: dict[str, Any] = {
            "method": context.resolve(request_def.method),
            "url": context.resolve(request_def.url),
            "headers": {k: context.resolve(v) for k, v in request_def.headers.items()},
        }

        if request_def.json is not None:
            result["json"] = cast(dict[str, object], context.resolve_all(request_def.json))

        if request_def.params is not None:
            result["params"] = cast(
                dict[str, str], context.resolve_all(request_def.params)
            )

        if request_def.data is not None:
            result["data"] = cast(
                dict[str, object], context.resolve_all(request_def.data)
            )

        return result
