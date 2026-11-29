from sqlalchemy import CheckConstraint, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, CreatedAtMixin, UUIDPrimaryKeyMixin


class Dataset(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Versão importada de um dataset de referência (ex.: FEBRL 1 do recordlinkage)."""

    __tablename__ = "datasets"
    __table_args__ = (
        UniqueConstraint("name", "version"),
        CheckConstraint("record_count >= 0", name="record_count_non_negative"),
        CheckConstraint("known_link_count >= 0", name="known_link_count_non_negative"),
    )

    name: Mapped[str] = mapped_column(String(100))
    source: Mapped[str] = mapped_column(String(100))
    version: Mapped[str] = mapped_column(String(50))
    record_count: Mapped[int]
    known_link_count: Mapped[int]
