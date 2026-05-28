"""Database query step executor.

Uses aiomysql to run parameterized SQL queries against MySQL databases.
By default only SELECT is allowed; DDL/DCL are always forbidden.
"""

from __future__ import annotations

import asyncio
import logging
import os
from typing import Any

logger = logging.getLogger(__name__)

_FORBIDDEN_KEYWORDS = ("DROP", "ALTER", "CREATE", "GRANT", "REVOKE", "TRUNCATE")
_WRITE_KEYWORDS = ("INSERT", "UPDATE", "DELETE")


class DbError(Exception):
    """Wraps database execution errors."""


class ForbiddenError(DbError):
    """Raised when a forbidden SQL operation is attempted."""


class DbExecutor:
    """Async MySQL executor using aiomysql connection pool.

    Usage:
        executor = DbExecutor("mysql://user:pass@localhost/db")
        result = await executor.execute("SELECT * FROM orders WHERE id = :oid", {"oid": 1})
        # {"rows": [{...}], "rowcount": 1}
        await executor.close()
    """

    def __init__(self, connection_string: str) -> None:
        import re

        self._pool = None
        self._closed = False

        # Parse mysql://user:pass@host:port/db
        m = re.match(
            r"mysql://(?P<user>[^:]+):(?P<password>[^@]+)@(?P<host>[^:/]+)(?::(?P<port>\d+))?/(?P<db>.+)",
            connection_string,
        )
        if not m:
            raise DbError(f"Invalid MySQL connection string: mysql://user:pass@host/db")

        self._conn_params = {
            "host": m.group("host"),
            "port": int(m.group("port") or 3306),
            "user": m.group("user"),
            "password": m.group("password"),
            "db": m.group("db"),
            "minsize": 2,
            "maxsize": 5,
        }

    async def _ensure_pool(self) -> None:
        if self._pool is not None:
            return
        try:
            import aiomysql  # type: ignore[import-untyped]

            self._pool = await aiomysql.create_pool(**self._conn_params)
        except ImportError:
            raise DbError("aiomysql is required for DB steps. Install with: pip install aiomysql")
        except Exception as exc:
            raise DbError(f"Failed to connect to database: {exc}") from exc

    def _validate_sql(self, sql: str) -> None:
        """Check SQL against forbidden and restricted operations."""
        stripped = sql.strip().upper()
        for kw in _FORBIDDEN_KEYWORDS:
            if stripped.startswith(kw) or f" {kw} " in stripped or f"\n{kw} " in stripped:
                raise ForbiddenError(f"SQL operation '{kw}' is forbidden in DB steps")

        allow_write = os.getenv("UTP_DB_ALLOW_WRITE", "").lower() == "true"
        if allow_write:
            return

        for kw in _WRITE_KEYWORDS:
            if stripped.startswith(kw) or f" {kw} " in stripped or f"\n{kw} " in stripped:
                raise ForbiddenError(
                    f"SQL operation '{kw}' is not allowed. Set UTP_DB_ALLOW_WRITE=true to enable."
                )

    async def execute(self, query: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        """Execute a parameterized SQL query and return rows + rowcount."""
        self._validate_sql(query)
        await self._ensure_pool()
        assert self._pool is not None

        import re

        import aiomysql  # type: ignore[import-untyped]

        converted = re.sub(r":(\w+)", r"%(\1)s", query)

        try:
            async with self._pool.acquire() as conn:
                async with conn.cursor(aiomysql.DictCursor) as cur:  # type: ignore[union-attr]
                    await asyncio.wait_for(
                        cur.execute(converted, params or {}),
                        timeout=10.0,
                    )
                    rows = await cur.fetchall()
                    return {
                        "rows": [dict(r) for r in rows],
                        "rowcount": cur.rowcount,
                    }
        except asyncio.TimeoutError:
            raise DbError("Database query timed out after 10 seconds")
        except ForbiddenError:
            raise
        except Exception as exc:
            raise DbError(f"Database query failed: {exc}") from exc

    async def close(self) -> None:
        if self._pool and not self._closed:
            self._pool.close()
            await self._pool.wait_closed()
            self._closed = True
