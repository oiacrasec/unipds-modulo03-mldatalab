import uuid
from collections.abc import Callable

from fastapi.testclient import TestClient

from app.modules.datasets.models import Dataset
from app.modules.persons.models import Person


def test_list_persons_is_paginated_and_ordered_by_surname(
    client: TestClient, make_person: Callable[..., Person]
) -> None:
    for surname in ["costa", "almeida", "barros"]:
        make_person(surname=surname)

    response = client.get("/api/v1/persons", params={"limit": 2, "offset": 1})

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 3
    assert (body["limit"], body["offset"]) == (2, 1)
    assert [item["surname"] for item in body["items"]] == ["barros", "costa"]


def test_search_matches_given_name_or_surname_ignoring_case(
    client: TestClient, make_person: Callable[..., Person]
) -> None:
    make_person(given_name="Lachlan", surname="berry")
    make_person(given_name="joshua", surname="LACHMAN")
    make_person(given_name="mia", surname="waller")

    body = client.get("/api/v1/persons", params={"q": "lach"}).json()

    assert body["total"] == 2
    assert {item["surname"] for item in body["items"]} == {"berry", "LACHMAN"}


def test_search_treats_like_wildcards_as_text(
    client: TestClient, make_person: Callable[..., Person]
) -> None:
    make_person(surname="waller")
    make_person(surname="100%_real")

    body = client.get("/api/v1/persons", params={"q": "%_"}).json()

    assert [item["surname"] for item in body["items"]] == ["100%_real"]


def test_list_can_be_filtered_by_dataset(
    client: TestClient, make_dataset: Callable[..., Dataset], make_person: Callable[..., Person]
) -> None:
    febrl1, febrl2 = make_dataset(), make_dataset()
    make_person(dataset_id=febrl1.id, surname="waller")
    make_person(dataset_id=febrl2.id, surname="berry")

    body = client.get("/api/v1/persons", params={"dataset_id": str(febrl2.id)}).json()

    assert [item["surname"] for item in body["items"]] == ["berry"]


def test_list_can_be_sorted_by_given_name(
    client: TestClient, make_person: Callable[..., Person]
) -> None:
    make_person(given_name="zoe", surname="adams")
    make_person(given_name="amy", surname="young")

    body = client.get("/api/v1/persons", params={"order_by": "given_name,surname"}).json()

    assert [item["given_name"] for item in body["items"]] == ["amy", "zoe"]


def test_list_can_be_sorted_descending(
    client: TestClient, make_person: Callable[..., Person]
) -> None:
    for surname in ["almeida", "costa", "barros"]:
        make_person(surname=surname)

    body = client.get("/api/v1/persons", params={"order_by": "-surname,-given_name"}).json()

    assert [item["surname"] for item in body["items"]] == ["costa", "barros", "almeida"]


def test_count_query_has_no_subquery(
    client: TestClient, make_person: Callable[..., Person], executed_selects: list[str]
) -> None:
    make_person()
    executed_selects.clear()

    client.get("/api/v1/persons", params={"q": "ab"})

    count_query = next(statement for statement in executed_selects if "count(" in statement)
    assert "FROM persons" in count_query
    assert "(SELECT" not in count_query.upper()


def test_list_runs_two_queries_regardless_of_page_size(
    client: TestClient, make_person: Callable[..., Person], executed_selects: list[str]
) -> None:
    for index in range(30):
        make_person(surname=f"surname-{index:02d}")
    executed_selects.clear()

    response = client.get("/api/v1/persons", params={"limit": 30})

    assert len(response.json()["items"]) == 30
    assert len(executed_selects) == 2  # contagem + página: sem N+1


def test_get_person_returns_all_source_fields(
    client: TestClient, make_person: Callable[..., Person]
) -> None:
    person = make_person(
        given_name="lachlan",
        surname="berry",
        postcode="4814",
        date_of_birth="19990219",
        soc_sec_id="7364009",
    )

    response = client.get(f"/api/v1/persons/{person.id}")

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == str(person.id)
    assert (body["postcode"], body["date_of_birth"], body["soc_sec_id"]) == (
        "4814",
        "19990219",
        "7364009",
    )


def test_get_unknown_person_returns_404(client: TestClient) -> None:
    response = client.get(f"/api/v1/persons/{uuid.uuid4()}")

    assert response.status_code == 404
    assert response.json() == {"detail": "Cadastro não encontrado."}


def test_invalid_parameters_return_422(client: TestClient) -> None:
    assert client.get("/api/v1/persons/not-a-uuid").status_code == 422
    assert client.get("/api/v1/persons", params={"limit": 101}).status_code == 422
    assert client.get("/api/v1/persons", params={"offset": -1}).status_code == 422
    assert client.get("/api/v1/persons", params={"q": "a"}).status_code == 422
    assert client.get("/api/v1/persons", params={"q": "x" * 101}).status_code == 422

    # Ordenação restrita às combinações com índice (o fastapi-filter puro aceitaria todas).
    for order_by in ["metadata", "soc_sec_id", "given_name", "-surname,given_name"]:
        response = client.get("/api/v1/persons", params={"order_by": order_by})
        assert response.status_code == 422, order_by
