"""AI provider selection.

``SKILLNOVA_AI_PROVIDER`` decides which provider serves requests:
- ``ollama`` (default): free local models, no API key.
- ``gemini`` (future): inactive stub until a dedicated phase adds the
  real integration behind a backend-only API key. Selecting it never
  calls a paid API automatically.
"""

from app.ai.base import BaseAiProvider
from app.ai.gemini_provider import GeminiProvider
from app.ai.ollama_provider import OllamaProvider
from app.core.config import Settings


def get_provider(settings: Settings) -> BaseAiProvider:
    if settings.ai_provider.strip().lower() == "gemini":
        return GeminiProvider(settings)
    return OllamaProvider(settings)
