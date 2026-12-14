"""Health-check business logic."""

from app.core.config import Settings


def get_health_status(settings: Settings) -> dict:
    return {
        "status": "ok",
        "service": settings.app_name,
        "environment": settings.environment,
    }
