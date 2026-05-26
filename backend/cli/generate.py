"""pscli generate — generate test cases from OpenAPI specs."""

import asyncio
from pathlib import Path

import typer

app = typer.Typer(
    name="generate", help="Generate test cases from API specs", no_args_is_help=True
)


@app.command(name="openapi")
def generate_openapi(
    url: str = typer.Argument(..., help="URL or file path to OpenAPI 3.x spec"),
    output_dir: str = typer.Option(
        "./generated", "--output-dir", "-o", help="Output directory for YAML files"
    ),
    base_url: str = typer.Option(
        "${BASE_URL}", "--base-url", "-b", help="Base URL for generated cases"
    ),
) -> None:
    """Generate YAML test cases from an OpenAPI 3.x specification.

    Example:
        pscli generate openapi https://petstore.swagger.io/v2/swagger.json
        pscli generate openapi ./docs/api.yaml -o ./cases/api/
    """
    from app.executor.common.openapi_parser import (
        fetch_openapi_spec,
        generate_all_cases,
    )

    spec_url = url
    try:
        spec = asyncio.run(fetch_openapi_spec(spec_url))
    except Exception as e:
        typer.echo(f"Error fetching OpenAPI spec: {e}", err=True)
        raise typer.Exit(code=1) from e

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    cases = generate_all_cases(spec)
    count = 0
    for filename, yaml_content in cases:
        filepath = out / filename
        filepath.write_text(yaml_content, encoding="utf-8")
        typer.echo(f"  Generated: {filepath}")
        count += 1

    typer.echo(f"\nGenerated {count} test cases in {out.resolve()}")
