"""Tests for DbExecutor — database query step."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.executor.db.db_executor import DbError, DbExecutor, ForbiddenError


class TestDbExecutorInit:
    def test_parses_connection_string(self) -> None:
        ex = DbExecutor("mysql://user:pass@localhost:3306/mydb")
        assert ex._conn_params["host"] == "localhost"
        assert ex._conn_params["port"] == 3306
        assert ex._conn_params["user"] == "user"
        assert ex._conn_params["password"] == "pass"
        assert ex._conn_params["db"] == "mydb"

    def test_parses_default_port(self) -> None:
        ex = DbExecutor("mysql://user:pass@localhost/mydb")
        assert ex._conn_params["port"] == 3306

    def test_rejects_invalid_connection_string(self) -> None:
        with pytest.raises(DbError, match="Invalid MySQL connection string"):
            DbExecutor("not-a-valid-string")


class TestDbExecutorValidateSql:
    def test_allows_select(self) -> None:
        ex = DbExecutor("mysql://u:p@localhost/db")
        ex._validate_sql("SELECT * FROM orders")

    def test_allows_select_with_where(self) -> None:
        ex = DbExecutor("mysql://u:p@localhost/db")
        ex._validate_sql("SELECT * FROM orders WHERE id = :id")

    def test_forbids_drop(self) -> None:
        ex = DbExecutor("mysql://u:p@localhost/db")
        with pytest.raises(ForbiddenError, match="DROP"):
            ex._validate_sql("DROP TABLE orders")

    def test_forbids_alter(self) -> None:
        ex = DbExecutor("mysql://u:p@localhost/db")
        with pytest.raises(ForbiddenError, match="ALTER"):
            ex._validate_sql("ALTER TABLE orders ADD COLUMN x INT")

    def test_forbids_create(self) -> None:
        ex = DbExecutor("mysql://u:p@localhost/db")
        with pytest.raises(ForbiddenError, match="CREATE"):
            ex._validate_sql("CREATE TABLE x (id INT)")

    def test_forbids_truncate(self) -> None:
        ex = DbExecutor("mysql://u:p@localhost/db")
        with pytest.raises(ForbiddenError, match="TRUNCATE"):
            ex._validate_sql("TRUNCATE TABLE orders")

    def test_forbids_insert_by_default(self) -> None:
        ex = DbExecutor("mysql://u:p@localhost/db")
        with pytest.raises(ForbiddenError, match="INSERT"):
            ex._validate_sql("INSERT INTO orders VALUES (1)")

    def test_forbids_update_by_default(self) -> None:
        ex = DbExecutor("mysql://u:p@localhost/db")
        with pytest.raises(ForbiddenError, match="UPDATE"):
            ex._validate_sql("UPDATE orders SET status = 'paid'")

    def test_forbids_delete_by_default(self) -> None:
        ex = DbExecutor("mysql://u:p@localhost/db")
        with pytest.raises(ForbiddenError, match="DELETE"):
            ex._validate_sql("DELETE FROM orders")

    @patch.dict("os.environ", {"UTP_DB_ALLOW_WRITE": "true"}, clear=False)
    def test_allows_insert_when_env_set(self) -> None:
        ex = DbExecutor("mysql://u:p@localhost/db")
        ex._validate_sql("INSERT INTO orders VALUES (1)")  # should not raise

    @patch.dict("os.environ", {"UTP_DB_ALLOW_WRITE": "true"}, clear=False)
    def test_allows_update_when_env_set(self) -> None:
        ex = DbExecutor("mysql://u:p@localhost/db")
        ex._validate_sql("UPDATE orders SET x=1")  # should not raise

    @patch.dict("os.environ", {"UTP_DB_ALLOW_WRITE": "true"}, clear=False)
    def test_still_forbids_ddl_even_when_write_allowed(self) -> None:
        ex = DbExecutor("mysql://u:p@localhost/db")
        with pytest.raises(ForbiddenError):
            ex._validate_sql("DROP TABLE orders")


class TestDbExecutorExecute:
    @pytest.mark.asyncio
    async def test_returns_rows_and_rowcount(self) -> None:
        mock_pool = MagicMock()
        mock_pool.wait_closed = AsyncMock()
        mock_conn = MagicMock()
        mock_cursor = AsyncMock()
        mock_cursor.rowcount = 2
        mock_cursor.fetchall.return_value = [
            {"id": 1, "name": "Alice"},
            {"id": 2, "name": "Bob"},
        ]
        mock_conn.cursor.return_value.__aenter__.return_value = mock_cursor
        mock_pool.acquire.return_value.__aenter__.return_value = mock_conn

        with patch(
            "aiomysql.create_pool", AsyncMock(return_value=mock_pool)
        ), patch("aiomysql.DictCursor", MagicMock()):
            ex = DbExecutor("mysql://u:p@localhost/db")
            result = await ex.execute("SELECT * FROM users")
            assert result["rowcount"] == 2
            assert len(result["rows"]) == 2
            assert result["rows"][0]["name"] == "Alice"
            await ex.close()

    @pytest.mark.asyncio
    async def test_converts_param_style(self) -> None:
        mock_pool = MagicMock()
        mock_pool.wait_closed = AsyncMock()
        mock_conn = MagicMock()
        mock_cursor = AsyncMock()
        mock_cursor.rowcount = 1
        mock_cursor.fetchall.return_value = [{"id": 1}]
        mock_conn.cursor.return_value.__aenter__.return_value = mock_cursor
        mock_pool.acquire.return_value.__aenter__.return_value = mock_conn

        with patch(
            "aiomysql.create_pool", AsyncMock(return_value=mock_pool)
        ), patch("aiomysql.DictCursor", MagicMock()):
            ex = DbExecutor("mysql://u:p@localhost/db")
            await ex.execute("SELECT * FROM users WHERE id = :uid", {"uid": 1})
            mock_cursor.execute.assert_called_once_with(
                "SELECT * FROM users WHERE id = %(uid)s", {"uid": 1}
            )
            await ex.close()

    @pytest.mark.asyncio
    async def test_rejects_insert_by_default(self) -> None:
        ex = DbExecutor("mysql://u:p@localhost/db")
        with pytest.raises(ForbiddenError):
            await ex.execute("INSERT INTO users VALUES (1, 'test')")

    @pytest.mark.asyncio
    async def test_connection_failure_wraps_error(self) -> None:
        with patch(
            "aiomysql.create_pool",
            AsyncMock(side_effect=Exception("Connection refused")),
        ):
            ex = DbExecutor("mysql://u:p@localhost/db")
            with pytest.raises(DbError, match="Failed to connect"):
                await ex.execute("SELECT 1")
