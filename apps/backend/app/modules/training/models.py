import uuid
from datetime import datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import (
    Base,
    CreatedAtMixin,
    JobStatus,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
    enum_check,
)


class ModelType(StrEnum):
    LOGISTIC_REGRESSION = "logistic_regression"
    MLP = "mlp"


class MetricSplit(StrEnum):
    VALIDATION = "validation"
    TEST = "test"


class TrainingJob(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Um treinamento prepara os dados uma vez e treina baseline e MLP sobre os mesmos conjuntos."""

    __tablename__ = "training_jobs"
    __table_args__ = (
        enum_check("status", JobStatus, "status_valid"),
        CheckConstraint("progress BETWEEN 0 AND 100", name="progress_range"),
        CheckConstraint(
            "finished_at IS NULL OR started_at IS NULL OR finished_at >= started_at",
            name="finished_after_started",
        ),
        Index(None, "dataset_id"),
        Index(None, "created_at"),
    )

    dataset_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("datasets.id", ondelete="RESTRICT"))
    status: Mapped[str] = mapped_column(
        String(20), default=JobStatus.PENDING, server_default=JobStatus.PENDING
    )
    progress: Mapped[int] = mapped_column(SmallInteger, default=0, server_default="0")
    parameters: Mapped[dict[str, Any]] = mapped_column(
        JSONB, default=dict, server_default=text("'{}'::jsonb")
    )
    celery_task_id: Mapped[str | None] = mapped_column(String(255))
    error_message: Mapped[str | None] = mapped_column(Text)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class TrainedModel(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "trained_models"
    __table_args__ = (
        UniqueConstraint("training_job_id", "model_type"),
        enum_check("model_type", ModelType, "model_type_valid"),
        CheckConstraint("threshold BETWEEN 0 AND 1", name="threshold_range"),
        # No máximo um modelo ativo, garantido pelo banco.
        Index(
            "uq_trained_models_single_active",
            "is_active",
            unique=True,
            postgresql_where=text("is_active"),
        ),
    )

    training_job_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("training_jobs.id", ondelete="RESTRICT")
    )
    model_type: Mapped[str] = mapped_column(String(30))
    artifact_path: Mapped[str] = mapped_column(String(500))
    feature_version: Mapped[str] = mapped_column(String(50))
    feature_names: Mapped[list[str]] = mapped_column(JSONB)
    threshold: Mapped[float]
    parameters: Mapped[dict[str, Any]] = mapped_column(
        JSONB, default=dict, server_default=text("'{}'::jsonb")
    )
    is_active: Mapped[bool] = mapped_column(default=False, server_default=text("false"))


class TrainingMetric(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "training_metrics"
    __table_args__ = (
        UniqueConstraint("trained_model_id", "split"),
        enum_check("split", MetricSplit, "split_valid"),
        CheckConstraint(
            "precision BETWEEN 0 AND 1 AND recall BETWEEN 0 AND 1 "
            "AND f1 BETWEEN 0 AND 1 AND pr_auc BETWEEN 0 AND 1",
            name="scores_range",
        ),
        CheckConstraint(
            "tp >= 0 AND fp >= 0 AND tn >= 0 AND fn >= 0", name="confusion_matrix_non_negative"
        ),
    )

    trained_model_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("trained_models.id", ondelete="RESTRICT")
    )
    split: Mapped[str] = mapped_column(String(20))
    precision: Mapped[float]
    recall: Mapped[float]
    f1: Mapped[float]
    pr_auc: Mapped[float]
    tp: Mapped[int]
    fp: Mapped[int]
    tn: Mapped[int]
    fn: Mapped[int]
