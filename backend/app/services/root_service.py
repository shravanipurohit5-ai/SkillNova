"""Root endpoint business logic."""

from app.core.config import Settings


def get_root_info(settings: Settings) -> dict:
    return {
        "service": settings.app_name,
        "message": f"Welcome to {settings.app_name} API.",
        "tagline": settings.tagline,
    }
