import logging

from fastapi import FastAPI

from app.core.config import get_settings
from app.modules.health.router import router as health_router

settings = get_settings()
logging.basicConfig(level=settings.log_level)

app = FastAPI(
    title=settings.app_name,
    summary="Laboratório para experimentação, treinamento e uso de modelos de Machine Learning.",
)
app.include_router(health_router)
