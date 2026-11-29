"""persons given_name sort index: cobre a ordenação given_name,surname da listagem

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-29 01:12:49.773301
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0002"
down_revision: str | Sequence[str] | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_index(
        op.f("ix_persons_given_name_surname_id"),
        "persons",
        ["given_name", "surname", "id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_persons_given_name_surname_id"), table_name="persons")
