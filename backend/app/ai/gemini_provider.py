"""Future Google Gemini provider — INACTIVE STUB (no API calls made).

This provider is deliberately not implemented yet:
- Selecting it never triggers a Gemini request or any paid usage.
- It only reports that activation is pending a future phase in which
  a real integration will be added behind a backend-only API key
  (``GEMINI_API_KEY`` / ``GOOGLE_API_KEY`` in ``backend/.env``) and an
  explicit ``SKILLNOVA_AI_PROVIDER=gemini`` setting.
- The default provider remains local Ollama, which needs no key.

The API key (when eventually provided) must stay in backend
environment variables and never appear in frontend code.
"""

from app.ai.base import AiProviderNotConfiguredError, BaseAiProvider
from app.core.config import Settings

_NOT_ACTIVATED_MESSAGE = (
    "Gemini provider is not activated yet. SkillNova AI currently uses "
    "the local Ollama provider by default. Gemini integration will be "
    "added in a future phase when an API key is provided in the backend "
    ".env (GEMINI_API_KEY) and SKILLNOVA_AI_PROVIDER=gemini is set "
    "explicitly. No Gemini API call was made."
)


class GeminiProvider(BaseAiProvider):
    """Placeholder for a future cloud provider. Never calls any API."""

    name = "gemini"

    def __init__(self, settings: Settings) -> None:
        super().__init__(settings)

    def check_status(self) -> dict:
        return {
            "available": False,
            "ai_provider": self.name,
            "model": self._settings.gemini_model,
            "installed_models": [],
            "message": _NOT_ACTIVATED_MESSAGE,
        }

    def chat(
        self,
        *,
        message: str,
        language: str,
        model: str | None = None,
    ) -> dict:
        raise AiProviderNotConfiguredError(_NOT_ACTIVATED_MESSAGE)
