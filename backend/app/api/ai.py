"""AI Learning Assistant routes (default: local Ollama; Gemini future stub)."""

from fastapi import APIRouter, Depends, HTTPException

from app.core.config import Settings, get_settings
from app.schemas.ai import AiChatRequest, AiChatResponse, AiStatusResponse
from app.services import local_ai_service

router = APIRouter(prefix="/ai", tags=["AI Assistant"])


@router.get("/status", response_model=AiStatusResponse)
def ai_status(settings: Settings = Depends(get_settings)) -> dict:
    return local_ai_service.check_status(settings)


@router.post("/chat", response_model=AiChatResponse)
def ai_chat(request: AiChatRequest, settings: Settings = Depends(get_settings)) -> dict:
    try:
        return local_ai_service.chat(
            message=request.message,
            language=request.language,
            settings=settings,
            model=request.model,
        )
    except local_ai_service.AiProviderUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
