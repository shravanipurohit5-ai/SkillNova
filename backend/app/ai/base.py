"""AI provider interface shared by local and (future) cloud providers.

Providers are Python classes selected by ``SKILLNOVA_AI_PROVIDER``.
The default provider is Ollama (local, free, no API key). A Gemini
provider exists only as an inactive stub until a future phase adds a
real integration behind an explicitly provided backend API key.
"""

from abc import ABC, abstractmethod

from app.core.config import Settings


class AiProviderUnavailableError(Exception):
    """Raised when the selected AI provider cannot serve a request (HTTP 503)."""


class OllamaUnavailableError(AiProviderUnavailableError):
    """Raised specifically when the local Ollama server/model is unavailable."""


class AiProviderNotConfiguredError(AiProviderUnavailableError):
    """Raised when a provider is selected but not (yet) activated/configured."""


class BaseAiProvider(ABC):
    """Contract every AI provider must implement."""

    name: str = "base"

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    @abstractmethod
    def check_status(self) -> dict:
        """Return {available, ai_provider, model, installed_models, message}."""

    @abstractmethod
    def chat(
        self,
        *,
        message: str,
        language: str,
        model: str | None = None,
    ) -> dict:
        """Return {provider, ai_provider, model, language, reply}."""

    def generate_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        model: str | None = None,
    ) -> dict:
        """Return a parsed JSON object from the model (structured output).

        Providers that cannot do this (e.g. the inactive Gemini stub)
        inherit this default, which reports not-configured instead of
        pretending.
        """
        raise AiProviderNotConfiguredError(
            f"Provider '{self.name}' does not support structured JSON generation."
        )
