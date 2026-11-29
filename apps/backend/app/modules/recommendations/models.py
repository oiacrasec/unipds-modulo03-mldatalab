import uuid
from enum import StrEnum
from typing import Any

from sqlalchemy import CheckConstraint, ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin, enum_check


class ReviewStatus(StrEnum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    DISMISSED = "dismissed"


class Recommendation(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Par de cadastros potencialmente duplicado, para revisão humana."""

    __tablename__ = "recommendations"
    __table_args__ = (
        # Par canônico + unicidade por análise: reexecutar a tarefa não duplica recomendações.
        CheckConstraint("person_a_id < person_b_id", name="canonical_pair"),
        UniqueConstraint("analysis_job_id", "person_a_id", "person_b_id"),
        CheckConstraint("score BETWEEN 0 AND 1", name="score_range"),
        enum_check("review_status", ReviewStatus, "review_status_valid"),
        Index(None, "person_a_id"),
        Index(None, "person_b_id"),
    )

    analysis_job_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("analysis_jobs.id", ondelete="RESTRICT")
    )
    person_a_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("persons.id", ondelete="RESTRICT"))
    person_b_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("persons.id", ondelete="RESTRICT"))
    score: Mapped[float]
    features: Mapped[dict[str, Any]] = mapped_column(JSONB)
    review_status: Mapped[str] = mapped_column(
        String(20), default=ReviewStatus.PENDING, server_default=ReviewStatus.PENDING
    )
