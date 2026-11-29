import uuid

from app.core.exceptions import NotFoundError
from app.core.pagination import Page
from app.modules.persons.repository import PersonRepository
from app.modules.persons.schemas import PersonFilter, PersonRead


class PersonService:
    def __init__(self, repository: PersonRepository) -> None:
        self._repository = repository

    def list_persons(self, filters: PersonFilter) -> Page[PersonRead]:
        return self._repository.paginate(filters)

    def get_person(self, person_id: uuid.UUID) -> PersonRead:
        person = self._repository.get(person_id)
        if person is None:
            raise NotFoundError("Cadastro não encontrado.")
        return PersonRead.model_validate(person)
