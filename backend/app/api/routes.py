"""API routes. Handlers stay thin: they delegate to the services layer."""

from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings
from app.schemas.common import HealthResponse, RootResponse
from app.services import health_service, root_service

router = APIRouter()


@router.get("/", response_model=RootResponse, tags=["Root"])
def read_root(settings: Settings = Depends(get_settings)) -> dict:
    return root_service.get_root_info(settings)


@router.get("/health", response_model=HealthResponse, tags=["Health"])
def health_check(settings: Settings = Depends(get_settings)) -> dict:
    return health_service.get_health_status(settings)
