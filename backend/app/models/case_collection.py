import json

from sqlalchemy import ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin


class CaseCollection(TimestampMixin, Base):
    __tablename__ = "case_collections"

    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    case_ids_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)

    project = relationship("Project")
    creator = relationship("User", foreign_keys=[created_by])

    @property
    def case_ids(self) -> list[int]:
        return json.loads(self.case_ids_json) if self.case_ids_json else []

    @case_ids.setter
    def case_ids(self, ids: list[int]) -> None:
        self.case_ids_json = json.dumps(ids)

    __table_args__ = (
        UniqueConstraint("project_id", "name", name="uq_collections_project_name"),
    )
