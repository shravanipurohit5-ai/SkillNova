"""SkillNova AI — FastAPI application entry point.

Run locally from the ``backend/`` folder:

    uvicorn app.main:app --reload --host 127.0.0.1 --port 8002
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import logging

from app.api.ai import router as ai_router
from app.api.auth import router as auth_router
from app.api.automation import router as automation_router
from app.api.rag import router as rag_router
from app.api.studio import router as studio_router
from app.api.recommendations import router as recommendations_router
from app.api.routes import router
from app.api.tutorials import router as tutorials_router
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.database.session import init_db

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        description=settings.tagline,
        version="0.1.0",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)
    try:
        init_db()
    except Exception:  # pragma: no cover - DB must not crash the whole app
        logger.exception("Database initialisation failed; auth routes unavailable")
    app.include_router(router)
    app.include_router(auth_router)
    app.include_router(recommendations_router)
    app.include_router(tutorials_router)
    app.include_router(ai_router)
    app.include_router(rag_router)
    app.include_router(studio_router)
    app.include_router(automation_router)

    return app


app = create_app()
