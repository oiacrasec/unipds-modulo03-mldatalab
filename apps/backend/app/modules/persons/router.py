import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi_filter import FilterDepends

from app.core.pagination import Page
from app.database.session import DbSession
from app.modules.persons.repository import PersonRepository
from app.modules.persons.schemas import PersonFilter, PersonRead
from app.modules.persons.service import PersonService

router = APIRouter(prefix="/persons", tags=["persons"])


def get_person_service(session: DbSession) -> PersonService:
    return PersonService(PersonRepository(session))


Service = Annotated[PersonService, Depends(get_person_service)]


@router.get("", summary="Listar pessoas")
def list_persons(
    service: Service, filters: Annotated[PersonFilter, FilterDepends(PersonFilter)]
) -> Page[PersonRead]:
    return service.list_persons(filters)


@router.get(
    "/{person_id}",
    summary="Consultar pessoa",
    responses={status.HTTP_404_NOT_FOUND: {"description": "Cadastro não encontrado."}},
)
def get_person(person_id: uuid.UUID, service: Service) -> PersonRead:
    return service.get_person(person_id)
