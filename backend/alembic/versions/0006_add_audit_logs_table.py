"""add_audit_logs_table

Revision ID: 0006_add_audit_logs_table
Revises: 0005_add_case_versions_table
Create Date: 2026-05-25 13:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0006_add_audit_logs_table"
down_revision: str | None = "0005_add_case_versions_table"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column(
            "user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False
        ),
        sa.Column(
            "project_id",
            sa.Integer(),
            sa.ForeignKey("projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("action", sa.String(20), nullable=False),
        sa.Column("resource_type", sa.String(30), nullable=False),
        sa.Column("resource_id", sa.Integer(), nullable=True),
        sa.Column("detail", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_audit_project", "audit_logs", ["project_id", "created_at"])
    op.create_index("idx_audit_user", "audit_logs", ["user_id"])


def downgrade() -> None:
    op.drop_index("idx_audit_user", table_name="audit_logs")
    op.drop_index("idx_audit_project", table_name="audit_logs")
    op.drop_table("audit_logs")
