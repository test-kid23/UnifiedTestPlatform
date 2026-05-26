from sqlalchemy import Boolean, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin
from app.models.tag import Tag, test_case_tags


class TestCase(TimestampMixin, Base):
    __tablename__ = "test_cases"

    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    type: Mapped[str] = mapped_column(String(20), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    yaml_content: Mapped[str | None] = mapped_column(Text, nullable=True)
    tags: Mapped[str | None] = mapped_column(String(500), nullable=True)  # deprecated: use tag_associations
    version: Mapped[int] = mapped_column(Integer, default=1)
    is_latest: Mapped[bool] = mapped_column(Boolean, default=True)
    created_by: Mapped[int] = mapped_column(
        ForeignKey("users.id"), nullable=False
    )
    updated_by: Mapped[int] = mapped_column(
        ForeignKey("users.id"), nullable=False
    )

    project = relationship("Project")
    creator = relationship("User", foreign_keys=[created_by])
    tag_associations: Mapped[list[Tag]] = relationship(
        "Tag", secondary=test_case_tags, lazy="selectin"
    )

    __table_args__ = (
        Index("idx_cases_project_type", "project_id", "type"),
    )


Index(
    "idx_cases_project_created",
    TestCase.project_id,
    TestCase.created_at.desc(),
)
