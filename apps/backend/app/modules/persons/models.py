import uuid

from sqlalchemy import ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, CreatedAtMixin, UUIDPrimaryKeyMixin


class Person(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Cadastro como veio do dataset de origem. Nunca é alterado pelas análises."""

    __tablename__ = "persons"
    __table_args__ = (
        # Reimportar o mesmo dataset não duplica registros; o mesmo rec_id pode existir em
        # datasets diferentes representando pessoas diferentes.
        UniqueConstraint("dataset_id", "source_record_id"),
        # Ground truth: registros com o mesmo source_entity_id no mesmo dataset são a mesma pessoa.
        Index(None, "dataset_id", "source_entity_id"),
        # Ordenações da listagem (PersonFilter.ordering_presets), com o id para estabilidade.
        Index(None, "surname", "given_name", "id"),
        Index(None, "given_name", "surname", "id"),
        # Busca por trecho do nome (ILIKE '%termo%').
        Index(
            "ix_persons_given_name_trgm",
            "given_name",
            postgresql_using="gin",
            postgresql_ops={"given_name": "gin_trgm_ops"},
        ),
        Index(
            "ix_persons_surname_trgm",
            "surname",
            postgresql_using="gin",
            postgresql_ops={"surname": "gin_trgm_ops"},
        ),
    )

    dataset_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("datasets.id", ondelete="RESTRICT"))
    source_record_id: Mapped[str] = mapped_column(String(100))
    source_entity_id: Mapped[str] = mapped_column(String(100))

    # Colunas do FEBRL como texto bruto: duplicatas podem ter datas inválidas e CEPs com zeros.
    given_name: Mapped[str | None] = mapped_column(String(255))
    surname: Mapped[str | None] = mapped_column(String(255))
    street_number: Mapped[str | None] = mapped_column(String(50))
    address_1: Mapped[str | None] = mapped_column(String(255))
    address_2: Mapped[str | None] = mapped_column(String(255))
    suburb: Mapped[str | None] = mapped_column(String(255))
    postcode: Mapped[str | None] = mapped_column(String(20))
    state: Mapped[str | None] = mapped_column(String(50))
    date_of_birth: Mapped[str | None] = mapped_column(String(20))
    soc_sec_id: Mapped[str | None] = mapped_column(String(50))
