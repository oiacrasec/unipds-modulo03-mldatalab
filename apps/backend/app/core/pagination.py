from typing import TypeVar

from fastapi import Query
from fastapi_pagination import LimitOffsetPage
from fastapi_pagination.customization import CustomizedPage, UseParamsFields

T = TypeVar("T")

MAX_PAGE_SIZE = 100

# Contrato {items, total, limit, offset}, com 20 itens por padrão e no máximo 100.
Page = CustomizedPage[
    LimitOffsetPage[T],
    UseParamsFields(limit=Query(20, ge=1, le=MAX_PAGE_SIZE, description="Itens por página.")),
]
