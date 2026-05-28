"""add_unique_collection_name

Revision ID: 0010_add_unique_collection_name
Revises: 0009_alter_case_ids_json_to_text
Create Date: 2026-05-26
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0010_add_unique_collection_name"
down_revision: str | None = "0009_alter_case_ids_json_to_text"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_unique_constraint(
        "uq_collections_project_name", "case_collections",
        ["project_id", "name"]
    )


def downgrade() -> None:
    op.drop_constraint("uq_collections_project_name", "case_collections", type_="unique")
