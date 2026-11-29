"""Desempenho da listagem com volume realista (100 mil cadastros, 20 vezes o FEBRL 2).

As consultas emitidas pelo endpoint são capturadas e reexecutadas com EXPLAIN ANALYZE para
confirmar o uso dos índices previstos.
"""

import json
import random
import string
import time
import uuid
from collections.abc import Callable
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, event, text
from sqlalchemy.orm import Session

from app.modules.datasets.models import Dataset

VOLUME = 100_000
MAX_RESPONSE_SECONDS = 0.5


@pytest.fixture
def large_dataset(db_session: Session, make_dataset: Callable[..., Dataset]) -> list[str]:
    """Carrega os cadastros via COPY e devolve os sobrenomes gerados."""
    dataset = make_dataset(record_count=VOLUME)
    rng = random.Random(42)
    surnames = ["".join(rng.choices(string.ascii_lowercase, k=8)) for _ in range(VOLUME)]
    given_names = ["".join(rng.choices(string.ascii_lowercase, k=6)) for _ in range(VOLUME)]

    raw = db_session.connection().connection.driver_connection
    assert raw is not None
    with (
        raw.cursor() as cursor,
        cursor.copy(
            "COPY persons (id, dataset_id, source_record_id, source_entity_id, given_name, "
            "surname) FROM STDIN"
        ) as copy,
    ):
        for index in range(VOLUME):
            copy.write_row(
                (
                    uuid.uuid4(),
                    dataset.id,
                    f"rec-{index}-org",
                    f"rec-{index}",
                    given_names[index],
                    surnames[index],
                )
            )
    db_session.execute(text("ANALYZE persons"))
    return surnames


def capture_queries(engine: Engine, call: Callable[[], Any]) -> list[tuple[str, Any]]:
    queries: list[tuple[str, Any]] = []

    def record(_conn: Any, _cursor: Any, statement: str, parameters: Any, *_args: Any) -> None:
        if statement.lstrip().upper().startswith("SELECT"):
            queries.append((statement, parameters))

    event.listen(engine, "before_cursor_execute", record)
    try:
        call()
    finally:
        event.remove(engine, "before_cursor_execute", record)
    return queries


def explain(session: Session, statement: str, parameters: Any) -> str:
    raw = session.connection().connection.driver_connection
    assert raw is not None
    with raw.cursor() as cursor:
        cursor.execute(f"EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) {statement}", parameters)
        row = cursor.fetchone()
    assert row is not None
    return json.dumps(row[0])


def timed_get(client: TestClient, params: dict[str, Any]) -> float:
    started = time.perf_counter()
    response = client.get("/api/v1/persons", params=params)
    elapsed = time.perf_counter() - started
    assert response.status_code == 200
    return elapsed


def test_default_listing_uses_sort_index(
    client: TestClient, db_session: Session, test_engine: Engine, large_dataset: list[str]
) -> None:
    queries = capture_queries(test_engine, lambda: client.get("/api/v1/persons"))
    page_statement, page_parameters = queries[-1]

    plan = explain(db_session, page_statement, page_parameters)

    assert "ix_persons_surname_given_name_id" in plan
    assert timed_get(client, {}) < MAX_RESPONSE_SECONDS


@pytest.mark.parametrize(
    ("order_by", "index"),
    [
        ("given_name,surname", "ix_persons_given_name_surname_id"),
        ("-surname,-given_name", "ix_persons_surname_given_name_id"),
    ],
)
def test_other_orderings_use_their_index(
    client: TestClient,
    db_session: Session,
    test_engine: Engine,
    large_dataset: list[str],
    order_by: str,
    index: str,
) -> None:
    queries = capture_queries(
        test_engine, lambda: client.get("/api/v1/persons", params={"order_by": order_by})
    )
    page_statement, page_parameters = queries[-1]

    plan = explain(db_session, page_statement, page_parameters)

    assert index in plan
    assert '"Sort"' not in plan  # o índice entrega a ordem; nada é ordenado em memória


def test_search_uses_trigram_indexes(
    client: TestClient, db_session: Session, test_engine: Engine, large_dataset: list[str]
) -> None:
    term = large_dataset[12_345][1:6]
    queries = capture_queries(
        test_engine, lambda: client.get("/api/v1/persons", params={"q": term})
    )

    for statement, parameters in queries:  # contagem e página
        plan = explain(db_session, statement, parameters)
        assert "ix_persons_surname_trgm" in plan
        assert "ix_persons_given_name_trgm" in plan
    assert timed_get(client, {"q": term}) < MAX_RESPONSE_SECONDS
