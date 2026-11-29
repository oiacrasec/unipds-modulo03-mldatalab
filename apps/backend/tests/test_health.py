from collections.abc import Iterator
from unittest.mock import MagicMock, create_autospec

import pytest
from fastapi.testclient import TestClient
from redis import Redis
from redis.exceptions import ConnectionError as RedisConnectionError
from sqlalchemy import Engine, create_engine
from sqlalchemy.exc import OperationalError

from app.core.config import get_settings
from app.main import app
from app.modules.health.router import get_health_service
from app.modules.health.service import HealthService


@pytest.fixture(autouse=True)
def clear_dependency_overrides() -> Iterator[None]:
    yield
    app.dependency_overrides.clear()


def build_client(engine: Engine, redis_client: Redis) -> TestClient:
    service = HealthService(engine=engine, redis_client=redis_client, settings=get_settings())
    app.dependency_overrides[get_health_service] = lambda: service
    return TestClient(app)


def available_database() -> Engine:
    return create_engine("sqlite://")


def unavailable_database() -> Engine:
    engine: MagicMock = create_autospec(Engine, instance=True)
    engine.connect.side_effect = OperationalError("SELECT 1", {}, Exception("down"))
    return engine


def available_redis() -> Redis:
    redis_client: MagicMock = create_autospec(Redis, instance=True)
    redis_client.ping.return_value = True
    return redis_client


def unavailable_redis() -> Redis:
    redis_client: MagicMock = create_autospec(Redis, instance=True)
    redis_client.ping.side_effect = RedisConnectionError("down")
    return redis_client


def test_health_returns_ok_when_dependencies_are_available() -> None:
    client = build_client(available_database(), available_redis())

    response = client.get("/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["checks"] == {
        "database": {"status": "ok", "detail": None},
        "redis": {"status": "ok", "detail": None},
    }


def test_health_returns_503_when_redis_is_unavailable() -> None:
    client = build_client(available_database(), unavailable_redis())

    response = client.get("/health")

    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "degraded"
    assert body["checks"]["database"]["status"] == "ok"
    assert body["checks"]["redis"] == {"status": "unavailable", "detail": "ConnectionError"}


def test_health_returns_503_when_database_is_unavailable() -> None:
    client = build_client(unavailable_database(), available_redis())

    response = client.get("/health")

    assert response.status_code == 503
    assert response.json()["checks"]["database"] == {
        "status": "unavailable",
        "detail": "OperationalError",
    }


def test_openapi_documents_health_endpoint() -> None:
    response = TestClient(app).get("/openapi.json")

    assert response.status_code == 200
    assert "/health" in response.json()["paths"]
