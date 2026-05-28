"""add_case_id_to_executions

Revision ID: 0007_add_case_id_to_executions
Revises: 27ebfba8a66e
Create Date: 2026-05-26
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0007_add_case_id_to_executions"
down_revision: str | None = "27ebfba8a66e"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("executions", sa.Column("case_id", sa.Integer(), nullable=True))
    op.create_foreign_key(
        None, "executions", "test_cases",
        ["case_id"], ["id"], ondelete="SET NULL"
    )
    op.create_index("idx_executions_case_id", "executions", ["case_id"])


def downgrade() -> None:
    op.drop_index("idx_executions_case_id", table_name="executions")
    op.drop_constraint(None, "executions", type_="foreignkey")
    op.drop_column("executions", "case_id")
