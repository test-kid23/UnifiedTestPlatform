"""OpenAPI spec parser — generates YAML test cases from OpenAPI 3.x specs."""

from __future__ import annotations

import re

import httpx
import yaml

# Map OpenAPI parameter types to placeholder variables
TYPE_PLACEHOLDERS: dict[str, str] = {
    "string": '"example_string"',
    "integer": "1",
    "number": "1.0",
    "boolean": "true",
    "array": "[]",
}


def generate_case_yaml(
    path: str,
    method: str,
    operation: dict,
    base_url: str = "${BASE_URL}",
) -> str:
    """Generate a YAML test case string from an OpenAPI operation."""
    operation_id = operation.get("operationId", f"{method}_{path}")
    safe_name = re.sub(r"[^\w]", "_", operation_id)
    summary = operation.get("summary", operation_id)

    lines = [
        f"name: {summary}",
        "type: api",
        f"description: Auto-generated from OpenAPI — {method.upper()} {path}",
        "variables:",
        f"  base_url: \"{base_url}\"",
        "steps:",
        f"  - step: {summary}",
        "    request:",
        f"      method: {method.upper()}",
        f"      url: ${{base_url}}{path}",
    ]

    # Path parameters
    path_params = operation.get("parameters", [])
    query_params = [p for p in path_params if p.get("in") == "query"]
    path_params_in_path = [
        p for p in path_params if p.get("in") == "path"
    ]

    # Build headers from parameters and requestBody content
    headers = {"Content-Type": "application/json"}
    request_body = operation.get("requestBody", {})
    body_content = request_body.get("content", {})
    if "application/json" in body_content:
        schema = body_content["application/json"].get("schema", {})
        props = schema.get("properties", {})
        json_body = {
            name: TYPE_PLACEHOLDERS.get(prop.get("type", "string"), '"value"')
            for name, prop in props.items()
        }
        if json_body:
            lines.append("      headers:")
            for k, v in headers.items():
                lines.append(f"        {k}: {v}")
            lines.append("      json:")
            for k, v in json_body.items():
                lines.append(f"        {k}: {v}")
    elif query_params:
        lines.append("      params:")
        for p in query_params:
            name = p["name"]
            ptype = p.get("schema", {}).get("type", "string")
            placeholder = TYPE_PLACEHOLDERS.get(ptype, '"value"')
            lines.append(f"        {name}: {placeholder}")

    lines.append("    extract:")
    lines.append('      response_body: "${RESPONSE}"')
    lines.append("    assert:")
    lines.append('      - path: "${STATUS}"')
    lines.append("        operator: eq")
    lines.append("        expect: 200")

    return "\n".join(lines) + "\n"


async def fetch_openapi_spec(url: str) -> dict:
    """Fetch and parse an OpenAPI spec from a URL."""
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.get(url)
        response.raise_for_status()
        content_type = response.headers.get("content-type", "")
        if "yaml" in content_type or url.endswith((".yaml", ".yml")):
            return yaml.safe_load(response.text)
        return response.json()


def generate_all_cases(spec: dict) -> list[tuple[str, str]]:
    """Generate YAML cases for all paths in an OpenAPI spec."""
    cases: list[tuple[str, str]] = []
    paths = spec.get("paths", {})

    for path, methods in paths.items():
        for method in ["get", "post", "put", "patch", "delete"]:
            if method in methods:
                operation = methods[method]
                yaml_content = generate_case_yaml(path, method, operation)
                operation_id = operation.get(
                    "operationId", f"{method}_{path}"
                )
                safe_name = re.sub(r"[^\w]", "_", operation_id)
                cases.append((f"{safe_name}.yaml", yaml_content))

    return cases
