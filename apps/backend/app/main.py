import logging

from fastapi import FastAPI
from fastapi_pagination import add_pagination

from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.modules.health.router import router as health_router
from app.modules.persons.router import router as persons_router

API_V1_PREFIX = "/api/v1"

settings = get_settings()
logging.basicConfig(level=settings.log_level)

app = FastAPI(
    title=settings.app_name,
    summary="Laboratório para experimentação, treinamento e uso de modelos de Machine Learning.",
)
register_exception_handlers(app)
app.include_router(health_router)
app.include_router(persons_router, prefix=API_V1_PREFIX)
add_pagination(app)
