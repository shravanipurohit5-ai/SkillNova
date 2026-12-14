"""Modular AI provider package (Python only).

- ``base``:     provider interface + unavailable/not-configured errors
- ``ollama_provider``: default local provider (free, no API key)
- ``gemini_provider``: future cloud provider stub (inactive, no calls)
- ``factory``:  selects the provider from the ``ai_provider`` setting
"""

from app.ai.base import (
    AiProviderNotConfiguredError,
    AiProviderUnavailableError,
    BaseAiProvider,
    OllamaUnavailableError,
)
from app.ai.factory import get_provider
from app.ai.gemini_provider import GeminiProvider
from app.ai.ollama_provider import OllamaProvider

__all__ = [
    "AiProviderNotConfiguredError",
    "AiProviderUnavailableError",
    "BaseAiProvider",
    "GeminiProvider",
    "OllamaProvider",
    "OllamaUnavailableError",
    "get_provider",
]
