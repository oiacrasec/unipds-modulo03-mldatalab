import logging

from redis import Redis
from redis.exceptions import RedisError
from sqlalchemy import Engine, text
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import Settings
from app.modules.health.schemas import ComponentHealth, HealthResponse

logger = logging.getLogger(__name__)


class HealthService:
    """Verifica se as dependências externas do backend estão acessíveis."""

    def __init__(self, engine: Engine, redis_client: Redis, settings: Settings) -> None:
        self._engine = engine
        self._redis_client = redis_client
        self._settings = settings

    def get_report(self) -> HealthResponse:
        checks = {
            "database": self._check_database(),
            "redis": self._check_redis(),
        }
        all_ok = all(check.status == "ok" for check in checks.values())
        return HealthResponse(
            status="ok" if all_ok else "degraded",
            app=self._settings.app_name,
            environment=self._settings.app_env,
            checks=checks,
        )

    def _check_database(self) -> ComponentHealth:
        try:
            with self._engine.connect() as connection:
                connection.execute(text("SELECT 1"))
        except SQLAlchemyError as exc:
            logger.warning("Database health check failed: %s", exc)
            return ComponentHealth(status="unavailable", detail=type(exc).__name__)
        return ComponentHealth(status="ok")

    def _check_redis(self) -> ComponentHealth:
        try:
            self._redis_client.ping()
        except RedisError as exc:
            logger.warning("Redis health check failed: %s", exc)
            return ComponentHealth(status="unavailable", detail=type(exc).__name__)
        return ComponentHealth(status="ok")
