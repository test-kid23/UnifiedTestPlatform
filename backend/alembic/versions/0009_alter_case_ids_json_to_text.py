"""alter_case_ids_json_to_text

Revision ID: 0009_alter_case_ids_json_to_text
Revises: 0008_add_case_collections
Create Date: 2026-05-26
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0009_alter_case_ids_json_to_text"
down_revision: str | None = "0008_add_case_collections"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.alter_column(
        "test_plans", "case_ids_json",
        existing_type=sa.String(2000),
        type_=sa.Text(),
        existing_nullable=False,
    )


def downgrade() -> None:
    op.alter_column(
        "test_plans", "case_ids_json",
        existing_type=sa.Text(),
        type_=sa.String(2000),
        existing_nullable=False,
    )
