from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin


class Execution(TimestampMixin, Base):
    __tablename__ = "executions"

    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    plan_id: Mapped[int] = mapped_column(
        ForeignKey("test_plans.id", ondelete="SET NULL"), nullable=True
    )
    case_id: Mapped[int | None] = mapped_column(
        ForeignKey("test_cases.id", ondelete="SET NULL"), nullable=True
    )
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    # pending / running / passed / failed / broken
    total_cases: Mapped[int] = mapped_column(Integer, default=0)
    passed_cases: Mapped[int] = mapped_column(Integer, default=0)
    failed_cases: Mapped[int] = mapped_column(Integer, default=0)
    broken_cases: Mapped[int] = mapped_column(Integer, default=0)
    duration_ms: Mapped[float] = mapped_column(default=0.0)
    result_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    # JSON summary of all case results
    triggered_by: Mapped[int] = mapped_column(
        ForeignKey("users.id"), nullable=False
    )
    trigger_type: Mapped[str] = mapped_column(
        String(20), nullable=False, default="manual"
    )

    project = relationship("Project")
    plan = relationship("TestPlan")
    case = relationship("TestCase")
    trigger_user = relationship("User", foreign_keys=[triggered_by])
