"""add setup_case_id to test_plans

Revision ID: 0012
Revises: 0011_sync_legacy_tags_to_m2m
Create Date: 2026-05-28
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0012_add_setup_case_id_to_plans"
down_revision: str | None = "0011_sync_legacy_tags_to_m2m"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "test_plans",
        sa.Column(
            "setup_case_id",
            sa.Integer(),
            sa.ForeignKey("test_cases.id", ondelete="SET NULL"),
            nullable=True,
        ),
    )


def downgrade() -> None:
    op.drop_column("test_plans", "setup_case_id")
