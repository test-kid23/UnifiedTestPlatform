import asyncio
from pathlib import Path

import typer

from app.executor.common.context import ExecutionContext
from app.executor.common.loader import CaseDef, load_case
from app.executor.common.validators import run_validator

app = typer.Typer(name="run", help="Run test cases/plans", no_args_is_help=True)


@app.command(name="case")
def run_case(
    case_path: str = typer.Argument(..., help="Path to YAML test case file"),
    env: str = typer.Option("dev", "--env", "-e", help="Environment name (for env vars)"),
) -> None:
    """Run a single YAML test case (Standalone mode).

    Example:
        pscli run case cases/api/smoke/health_check.yaml --env staging
    """
    yaml_file = Path(case_path)
    if not yaml_file.exists():
        typer.echo(f"Error: File not found: {case_path}", err=True)
        raise typer.Exit(code=1)

    yaml_text = yaml_file.read_text(encoding="utf-8")

    try:
        case_def = load_case(yaml_text)
    except ValueError as e:
        typer.echo(f"Error parsing YAML: {e}", err=True)
        raise typer.Exit(code=1) from e

    typer.echo(f"\nRunning: {case_def.name}")
    typer.echo(f"   Type: {case_def.type}")
    if case_def.tags:
        typer.echo(f"   Tags: {', '.join(case_def.tags)}")
    typer.echo("")

    ctx = ExecutionContext()

    # API type: execute HTTP request and validate
    if case_def.type == "api" and case_def.request:
        result = asyncio.run(_run_api_case(case_def, ctx))
        if result:
            typer.echo("All assertions passed!")
        else:
            typer.echo("Some assertions failed.", err=True)
            raise typer.Exit(code=1)

    # UI / mixed type: P1
    elif case_def.type in ("ui", "mixed"):
        typer.echo("UI/mixed case execution not yet implemented (P1)")
    else:
        typer.echo("Nothing to execute.", err=True)


async def _run_api_case(case_def: CaseDef, ctx: ExecutionContext) -> bool:
    """Execute HTTP request and assertions for an API case (Standalone mode).
    Returns True if all assertions pass."""
    import httpx

    req = case_def.request
    assert req is not None
    url = ctx.resolve(req.url)
    headers = {k: ctx.resolve(v) for k, v in req.headers.items()}

    typer.echo(f"   {req.method} {url}")

    async with httpx.AsyncClient() as client:
        try:
            response = await client.request(
                method=req.method,
                url=url,
                headers=headers,
                json=ctx.resolve_all(req.json) if req.json else None,
                params=ctx.resolve_all(req.params) if req.params else None,  # type: ignore[arg-type]
                timeout=30.0,
            )
        except httpx.RequestError as e:
            typer.echo(f"   Request failed: {e}", err=True)
            return False

    typer.echo(f"   Status: {response.status_code}")
    elapsed_ms = response.elapsed.total_seconds() * 1000
    typer.echo(f"   Time: {elapsed_ms:.0f}ms")

    # Run assertions
    all_passed = True
    for v in case_def.validators:
        if v.type == "eq" and v.args[0] == "status_code":
            result = run_validator("eq", response.status_code, v.args[1])
        elif v.type == "contains" and v.args[0] == "body":
            result = run_validator("contains", response.text, v.args[1])
        else:
            try:
                result = run_validator(v.type, *v.args)
            except Exception:
                result = run_validator(v.type, response.text, *v.args)

        icon = "PASS" if result.passed else "FAIL"
        typer.echo(f"   {icon} {v.type}: {result.message}")
        if not result.passed:
            all_passed = False

    return all_passed
