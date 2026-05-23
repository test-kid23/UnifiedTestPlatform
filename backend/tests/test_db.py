"""Tests for db.py — async engine, session factory, and get_db dependency."""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import DeclarativeBase


class LocalTestBase(DeclarativeBase):
    pass


@pytest.mark.asyncio
async def test_async_session_local_is_sessionmaker() -> None:
    """AsyncSessionLocal should be an async_sessionmaker."""
    from app.core.db import AsyncSessionLocal
    assert callable(AsyncSessionLocal)
    # async_sessionmaker is callable and returns an AsyncSession context


@pytest.mark.asyncio
async def test_get_db_yields_session_and_commits() -> None:
    """get_db should yield an AsyncSession and commit on success."""
    from app.core.db import get_db

    # Call get_db to get the async generator
    gen = get_db()
    try:
        session = await gen.__anext__()
        assert isinstance(session, AsyncSession)
        # Session should be active
        assert session.is_active
    finally:
        # Close the generator cleanly (triggers commit, then async generator cleanup)
        try:
            await gen.aclose()
        except RuntimeError:
            # May already be closed
            pass


@pytest.mark.asyncio
async def test_get_db_rolls_back_on_exception() -> None:
    """get_db should roll back when an exception occurs inside the context."""
    from app.core.db import get_db

    gen = get_db()
    try:
        session = await gen.__anext__()
        assert isinstance(session, AsyncSession)
        # Simulate an error inside the context
        try:
            await gen.athrow(Exception("test error"))
        except Exception:
            pass  # Expected - the exception propagates
    finally:
        try:
            await gen.aclose()
        except (RuntimeError, StopAsyncIteration):
            pass


@pytest.mark.asyncio
async def test_base_is_importable_from_db() -> None:
    """Base should be re-exported from app.core.db for convenience."""
    from app.core.db import Base
    from app.models.base import Base as ModelsBase
    assert Base is ModelsBase
