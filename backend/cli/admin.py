"""CLI admin commands — promote users to admin, etc."""

import asyncio

import typer
from sqlalchemy import select

from app.core.db import AsyncSessionLocal, engine
from app.models.user import User

app = typer.Typer(help="Admin management commands", no_args_is_help=True)


@app.command("promote")
def promote(username: str = typer.Option(..., "--username", "-u", help="Username to promote to admin")):
    """Promote a user to platform admin role."""

    async def _promote():
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(User).where(User.username == username))
            user = result.scalar_one_or_none()
            if user is None:
                typer.echo(f"Error: User '{username}' not found", err=True)
                raise typer.Exit(code=1)
            user.role = "admin"
            await session.commit()
            typer.echo(f"User '{username}' promoted to admin.")
        await engine.dispose()

    asyncio.run(_promote())
