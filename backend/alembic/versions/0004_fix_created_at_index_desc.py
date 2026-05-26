"""fix_created_at_index_desc

Revision ID: 0004_fix_created_at_index_desc
Revises: 0003_add_test_cases_table
Create Date: 2026-05-25 10:00:00.000000

"""

from collections.abc import Sequence

from sqlalchemy import inspect as sa_inspect
from sqlalchemy import text

from alembic import op

revision: str = "0004_fix_created_at_index_desc"
down_revision: str | None = "0003_add_test_cases_table"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa_inspect(conn)
    existing = [idx["name"] for idx in inspector.get_indexes("test_cases")]
    if "idx_cases_project_created" in existing:
        op.drop_index("idx_cases_project_created", table_name="test_cases")
    op.create_index(
        "idx_cases_project_created",
        "test_cases",
        ["project_id", text("created_at DESC")],
    )


def downgrade() -> None:
    conn = op.get_bind()
    inspector = sa_inspect(conn)
    existing = [idx["name"] for idx in inspector.get_indexes("test_cases")]
    if "idx_cases_project_created" in existing:
        op.drop_index("idx_cases_project_created", table_name="test_cases")
    op.create_index(
        "idx_cases_project_created",
        "test_cases",
        ["project_id", "created_at"],
    )
