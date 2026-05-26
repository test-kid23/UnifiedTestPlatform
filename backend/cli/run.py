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

    # UI / mixed type: P1 — exit with error instead of silent skip
    elif case_def.type in ("ui", "mixed"):
        typer.echo(
            "Error: UI/mixed case execution is not yet supported in CLI mode. "
            "Use the web UI runner instead.",
            err=True,
        )
        raise typer.Exit(code=1)
    else:
        typer.echo(f"Error: Unknown case type '{case_def.type}' or missing request definition", err=True)
        raise typer.Exit(code=1)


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


@app.command(name="suite")
def run_suite(
    suite_path: str = typer.Argument(..., help="Path to directory containing YAML cases"),
    env: str = typer.Option("dev", "--env", "-e", help="Environment name (for env vars)"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Show full output for each case"),
) -> None:
    """Run all YAML test cases in a directory (Standalone mode).

    Example:
        pscli run suite cases/api/smoke/ --env staging -v
    """
    import glob
    import os

    pattern = os.path.join(suite_path, "*.yaml")  # noqa: PTH118
    files = sorted(glob.glob(pattern))  # noqa: PTH207
    if not files:
        typer.echo(f"No YAML files found in: {suite_path}", err=True)
        raise typer.Exit(code=1)

    passed = failed = 0
    for f in files:
        name = Path(f).stem
        try:
            run_case(case_path=f, env=env)
            passed += 1
            if verbose:
                typer.echo(f"  [PASS] {name}")
        except typer.Exit:
            failed += 1
            typer.echo(f"  [FAIL] {name}")

    typer.echo(f"\n--- Suite Results: {passed} passed, {failed} failed ---")
    if failed:
        raise typer.Exit(code=1)


@app.command(name="plan")
def run_plan(
    plan_path: str = typer.Argument(..., help="Path to YAML plan file listing case files"),
    env: str = typer.Option("dev", "--env", "-e", help="Environment name (for env vars)"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Show full output for each case"),
) -> None:
    """Run cases listed in a YAML plan file (Standalone mode).

    Plan YAML format:
        name: Nightly Regression
        cases:
          - cases/api/login.yaml
          - cases/api/search.yaml

    Example:
        pscli run plan plans/nightly.yaml --env staging -v
    """
    yaml_file = Path(plan_path)
    if not yaml_file.exists():
        typer.echo(f"Error: File not found: {plan_path}", err=True)
        raise typer.Exit(code=1)

    import yaml

    try:
        plan = yaml.safe_load(yaml_file.read_text(encoding="utf-8"))
    except yaml.YAMLError as e:
        typer.echo(f"Error parsing plan YAML: {e}", err=True)
        raise typer.Exit(code=1) from e

    if not isinstance(plan, dict) or "cases" not in plan:
        typer.echo("Error: Plan must be a YAML mapping with a 'cases' list", err=True)
        raise typer.Exit(code=1)

    case_files = plan["cases"]
    typer.echo(f"\nPlan: {plan.get('name', plan_path)}")
    typer.echo(f"Cases: {len(case_files)}")
    typer.echo("")

    plan_dir = yaml_file.parent
    passed = failed = 0
    for case_rel in case_files:
        case_path = str(plan_dir / case_rel)
        try:
            run_case(case_path=case_path, env=env)
            passed += 1
            if verbose:
                typer.echo(f"  [PASS] {Path(case_rel).stem}")
        except typer.Exit:
            failed += 1

    typer.echo(f"\n--- Plan Results: {passed} passed, {failed} failed ---")
    if failed:
        raise typer.Exit(code=1)
