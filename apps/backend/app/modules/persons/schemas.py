import uuid
from datetime import datetime
from typing import ClassVar

from pydantic import BaseModel, ConfigDict, Field

from app.core.filtering import BaseFilter
from app.modules.persons.models import Person


class PersonFilter(BaseFilter):
    q: str | None = Field(
        default=None, min_length=2, max_length=100, description="Trecho do nome ou do sobrenome."
    )
    dataset_id: uuid.UUID | None = Field(default=None, description="Filtra por dataset.")
    order_by: list[str] | None = Field(
        default=["surname", "given_name"],
        description="surname,given_name ou given_name,surname; prefixo - para decrescente.",
    )

    class Constants(BaseFilter.Constants):
        model = Person
        search_field_name = "q"
        # Tipo definido pelo fastapi-filter (atributo de classe mutável na lib).
        search_model_fields = ["given_name", "surname"]  # noqa: RUF012
        # Cada combinação tem um índice (ix_persons_surname_given_name_id e
        # ix_persons_given_name_surname_id).
        ordering_presets: ClassVar[tuple[tuple[str, ...], ...]] = (
            ("surname", "given_name"),
            ("given_name", "surname"),
        )


class PersonRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    dataset_id: uuid.UUID
    source_record_id: str
    source_entity_id: str
    given_name: str | None
    surname: str | None
    street_number: str | None
    address_1: str | None
    address_2: str | None
    suburb: str | None
    postcode: str | None
    state: str | None
    date_of_birth: str | None
    soc_sec_id: str | None
    created_at: datetime
