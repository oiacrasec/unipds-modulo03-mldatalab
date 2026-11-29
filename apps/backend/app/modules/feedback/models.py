import uuid
from enum import StrEnum

from sqlalchemy import ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, CreatedAtMixin, UUIDPrimaryKeyMixin, enum_check


class FeedbackDecision(StrEnum):
    CONFIRMED = "confirmed"
    DISMISSED = "dismissed"


class Feedback(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Decisão humana sobre uma recomendação; várias por recomendação formam o histórico."""

    __tablename__ = "feedbacks"
    __table_args__ = (
        enum_check("decision", FeedbackDecision, "decision_valid"),
        Index(None, "recommendation_id", "created_at"),
    )

    recommendation_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("recommendations.id", ondelete="RESTRICT")
    )
    decision: Mapped[str] = mapped_column(String(20))
    comment: Mapped[str | None] = mapped_column(Text)
    reviewer: Mapped[str | None] = mapped_column(String(100))
