import uuid

from fastapi_pagination.ext.sqlalchemy import paginate
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.pagination import Page
from app.modules.persons.models import Person
from app.modules.persons.schemas import PersonFilter, PersonRead


class PersonRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get(self, person_id: uuid.UUID) -> Person | None:
        return self._session.get(Person, person_id)

    def paginate(self, filters: PersonFilter) -> Page[PersonRead]:
        query = filters.sort(filters.filter(select(Person)))
        # subquery_count=False: SELECT count(*) FROM persons WHERE ..., sem subquery.
        return paginate(self._session, query, subquery_count=False)
