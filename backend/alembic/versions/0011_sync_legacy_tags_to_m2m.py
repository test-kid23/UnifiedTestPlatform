"""sync legacy tags column to M2M test_case_tags table

Revision ID: 0011
Revises: 0010_add_unique_collection_name
Create Date: 2026-05-27
"""

from collections.abc import Sequence

from sqlalchemy import text

from alembic import op

revision: str = "0011_sync_legacy_tags_to_m2m"
down_revision: str | None = "0010_add_unique_collection_name"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    conn = op.get_bind()
    rows = conn.execute(
        text("SELECT id, project_id, tags FROM test_cases WHERE tags IS NOT NULL AND tags != ''")
    ).fetchall()

    for case_id, project_id, tags_str in rows:
        tag_names = [t.strip() for t in tags_str.split(",") if t.strip()]
        for name in tag_names:
            tag_row = conn.execute(
                text("SELECT id FROM tags WHERE project_id = :pid AND name = :name"),
                {"pid": project_id, "name": name},
            ).fetchone()

            if tag_row is None:
                result = conn.execute(
                    text(
                        "INSERT INTO tags (project_id, name, created_at, updated_at) "
                        "VALUES (:pid, :name, NOW(), NOW())"
                    ),
                    {"pid": project_id, "name": name},
                )
                tag_id = result.lastrowid
            else:
                tag_id = tag_row[0]

            conn.execute(
                text(
                    "INSERT IGNORE INTO test_case_tags (test_case_id, tag_id) "
                    "VALUES (:cid, :tid)"
                ),
                {"cid": case_id, "tid": tag_id},
            )


def downgrade() -> None:
    pass
