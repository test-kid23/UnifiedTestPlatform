"""Tests for ORM base classes: Base and TimestampMixin."""

import pytest
from sqlalchemy import Integer, String
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin


class SampleModel(Base, TimestampMixin):
    """Sample model for testing Base + TimestampMixin."""
    __tablename__ = "test_sample"
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    value: Mapped[int] = mapped_column(Integer, default=0)


@pytest.mark.asyncio
async def test_base_metadata_has_tables() -> None:
    """Base.metadata should contain registered table definitions."""
    assert "test_sample" in Base.metadata.tables
    column_names = set(Base.metadata.tables["test_sample"].columns.keys())
    assert column_names >= {"id", "created_at", "updated_at", "name", "value"}


@pytest.mark.asyncio
async def test_create_tables() -> None:
    """Tables should be creatable in SQLite in-memory without errors."""
    engine = create_async_engine("sqlite+aiosqlite://", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    # Verify the table was created by inspecting it
    async with engine.connect() as conn:
        result = await conn.run_sync(
            lambda sync_conn: sync_conn.dialect.has_table(sync_conn, "test_sample")
        )
        assert result is True
    await engine.dispose()


@pytest.mark.asyncio
async def test_insert_and_query() -> None:
    """Should be able to insert a record and query it back."""
    from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

    engine = create_async_engine("sqlite+aiosqlite://", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        obj = SampleModel(name="test1", value=42)
        session.add(obj)
        await session.commit()
        await session.refresh(obj)

        assert obj.id is not None
        assert obj.name == "test1"
        assert obj.value == 42
        assert obj.created_at is not None
        assert obj.updated_at is not None

    await engine.dispose()


@pytest.mark.asyncio
async def test_timestamp_mixin_auto_timestamps() -> None:
    """created_at and updated_at should be set automatically."""
    from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

    engine = create_async_engine("sqlite+aiosqlite://", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        obj = SampleModel(name="ts_test")
        session.add(obj)
        await session.commit()
        await session.refresh(obj)

        assert obj.created_at is not None
        assert obj.updated_at is not None
        # On initial creation, they should be very close to each other
        delta = obj.updated_at - obj.created_at
        assert abs(delta.total_seconds()) < 5.0

    await engine.dispose()


@pytest.mark.asyncio
async def test_timestamp_mixin_on_update() -> None:
    """updated_at should change when the record is modified."""
    import asyncio

    from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

    engine = create_async_engine("sqlite+aiosqlite://", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        obj = SampleModel(name="update_test")
        session.add(obj)
        await session.commit()
        await session.refresh(obj)
        original_updated_at = obj.updated_at

        # Wait briefly so timestamps differ
        await asyncio.sleep(0.1)
        obj.name = "updated_name"
        await session.commit()
        await session.refresh(obj)

        assert obj.updated_at > original_updated_at
        assert obj.name == "updated_name"

    await engine.dispose()
