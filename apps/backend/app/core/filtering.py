from typing import Any, ClassVar, cast

from fastapi_filter.contrib.sqlalchemy import Filter
from pydantic import ValidationInfo, field_validator
from sqlalchemy import Select, or_


def escape_like(term: str) -> str:
    """Trata %, _ e \\ digitados pelo usuário como texto, não como curingas do LIKE."""
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class BaseFilter(Filter):
    """Base dos filtros do projeto sobre o fastapi-filter, com três ajustes:

    - a busca (`search_field_name`) escapa curingas e usa `ILIKE ... ESCAPE`;
    - `order_by` só aceita as combinações de `ordering_presets`, cada uma coberta por um
      índice, todas na mesma direção (o fastapi-filter aceitaria qualquer atributo do model);
    - o `tiebreaker` (id) entra sempre por último, na mesma direção, para a paginação ser
      estável e o índice continuar utilizável.
    """

    class Constants(Filter.Constants):
        ordering_presets: ClassVar[tuple[tuple[str, ...], ...]] = ()
        tiebreaker: ClassVar[str] = "id"

    @field_validator("*", mode="after", check_fields=False)
    @classmethod
    def restrict_order_by(cls, value: Any, info: ValidationInfo) -> Any:
        if info.field_name != cls.Constants.ordering_field_name or not value:
            return value
        names = tuple(item.lstrip("+-") for item in value)
        if names not in cls.Constants.ordering_presets:
            allowed = "; ".join(",".join(preset) for preset in cls.Constants.ordering_presets)
            raise ValueError(f"Ordenação não suportada. Use uma destas: {allowed}.")
        if len({item.startswith("-") for item in value}) > 1:
            raise ValueError("Todos os campos da ordenação devem ter a mesma direção.")
        return value

    def filter(self, query: Select[Any]) -> Select[Any]:  # pyright: ignore[reportIncompatibleMethodOverride]
        search_name = self.Constants.search_field_name
        term = getattr(self, search_name, None)
        if term and hasattr(self.Constants, "search_model_fields"):
            pattern = f"%{escape_like(term)}%"
            query = query.where(
                or_(
                    *(
                        getattr(self.Constants.model, field).ilike(pattern, escape="\\")
                        for field in self.Constants.search_model_fields
                    )
                )
            )
        # Os demais filtros ficam com o fastapi-filter; a busca já foi aplicada acima.
        # A lib tipa o retorno como Query | Select; com um Select na entrada, sai um Select.
        remaining = self.model_copy(update={search_name: None})
        return cast(Select[Any], super(BaseFilter, remaining).filter(query))

    def sort(self, query: Select[Any]) -> Select[Any]:  # pyright: ignore[reportIncompatibleMethodOverride]
        query = cast(Select[Any], super().sort(query))
        tiebreaker = getattr(self.Constants.model, self.Constants.tiebreaker)
        descending = bool(self.ordering_values) and self.ordering_values[0].startswith("-")
        return query.order_by(tiebreaker.desc() if descending else tiebreaker.asc())
