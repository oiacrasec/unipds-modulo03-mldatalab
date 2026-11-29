import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    SmallInteger,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, JobStatus, TimestampMixin, UUIDPrimaryKeyMixin, enum_check


class AnalysisJob(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Inferência de duplicidades sobre um dataset usando um modelo treinado."""

    __tablename__ = "analysis_jobs"
    __table_args__ = (
        enum_check("status", JobStatus, "status_valid"),
        CheckConstraint("progress BETWEEN 0 AND 100", name="progress_range"),
        CheckConstraint(
            "finished_at IS NULL OR started_at IS NULL OR finished_at >= started_at",
            name="finished_after_started",
        ),
        CheckConstraint(
            "candidate_pairs_count IS NULL OR candidate_pairs_count >= 0",
            name="candidate_pairs_count_non_negative",
        ),
        CheckConstraint(
            "recommendations_count IS NULL OR recommendations_count >= 0",
            name="recommendations_count_non_negative",
        ),
        Index(None, "trained_model_id"),
        Index(None, "dataset_id"),
        Index(None, "created_at"),
    )

    trained_model_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("trained_models.id", ondelete="RESTRICT")
    )
    dataset_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("datasets.id", ondelete="RESTRICT"))
    status: Mapped[str] = mapped_column(
        String(20), default=JobStatus.PENDING, server_default=JobStatus.PENDING
    )
    progress: Mapped[int] = mapped_column(SmallInteger, default=0, server_default="0")
    parameters: Mapped[dict[str, Any]] = mapped_column(
        JSONB, default=dict, server_default=text("'{}'::jsonb")
    )
    candidate_pairs_count: Mapped[int | None]
    recommendations_count: Mapped[int | None]
    celery_task_id: Mapped[str | None] = mapped_column(String(255))
    error_message: Mapped[str | None] = mapped_column(Text)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
