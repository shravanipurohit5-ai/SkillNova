"""AI Learning Assistant service — provider facade (default: local Ollama).

Preserves the original ``chat``/``check_status`` signatures used by the
API layer, delegating to the provider selected by
``SKILLNOVA_AI_PROVIDER`` (default ``ollama``; ``gemini`` is an inactive
future stub that makes no API calls). No paid API is ever used
automatically, and no API key exists on the frontend.
"""

from app.ai.base import AiProviderUnavailableError, OllamaUnavailableError
from app.ai.factory import get_provider
from app.core.config import Settings

__all__ = [
    "AiProviderUnavailableError",
    "OllamaUnavailableError",
    "chat",
    "check_status",
    "get_provider",
]


def check_status(settings: Settings) -> dict:
    return get_provider(settings).check_status()


def chat(
    *,
    message: str,
    language: str,
    settings: Settings,
    model: str | None = None,
) -> dict:
    return get_provider(settings).chat(
        message=message,
        language=language,
        model=model,
    )
