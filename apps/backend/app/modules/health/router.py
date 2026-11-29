from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from app.core.config import get_settings
from app.core.redis import redis_client
from app.database.engine import engine
from app.modules.health.schemas import HealthResponse
from app.modules.health.service import HealthService

router = APIRouter(tags=["health"])


def get_health_service() -> HealthService:
    return HealthService(engine=engine, redis_client=redis_client, settings=get_settings())


@router.get(
    "/health",
    summary="Verificar disponibilidade",
    responses={
        status.HTTP_503_SERVICE_UNAVAILABLE: {
            "model": HealthResponse,
            "description": "Uma ou mais dependências estão indisponíveis.",
        }
    },
)
def health(
    response: Response,
    service: Annotated[HealthService, Depends(get_health_service)],
) -> HealthResponse:
    report = service.get_report()
    if report.status != "ok":
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return report
