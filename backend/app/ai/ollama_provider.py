"""Local AI provider — Ollama on this machine (free, no API key).

Uses only the Python standard library to call the local Ollama REST
API. Models are never downloaded automatically: a missing model
surfaces as a clear OllamaUnavailableError with a manual pull hint.
"""

import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from app.ai.base import BaseAiProvider, OllamaUnavailableError
from app.core.config import Settings

_SYSTEM_PROMPTS = {
    "en": (
        "You are SkillNova AI, a friendly learning assistant for school, "
        "college and engineering students. Explain programming, Python, "
        "AI and ML concepts in simple English, use small examples, and "
        "suggest a tiny practice exercise when it helps."
    ),
    "mr": (
        "तुम्ही SkillNova AI चे सहाय्यक आहात — शाळा, महाविद्यालय आणि "
        "अभियांत्रिकी विद्यार्थ्यांसाठी मैत्रीपूर्ण शिक्षण सहाय्यक. "
        "प्रोग्रामिंग, Python, AI आणि ML संकल्पना सोप्या मराठीत समजवा, "
        "छोटी उदाहरणे द्या आणि उपयुक्त असल्यास लहान सराव सुचवा."
    ),
    "hi": (
        "आप SkillNova AI के सहायक हैं — स्कूली, कॉलेज और इंजीनियरिंग "
        "छात्रों के लिए मित्रवत शिक्षण सहायक। प्रोग्रामिंग, Python, AI "
        "और ML अवधारणाओं को सरल हिंदी में समझाइए, छोटे उदाहरण दीजिए, "
        "और उपयोगी हो तो छोटा अभ्यास सुझाइए।"
    ),
}


class OllamaProvider(BaseAiProvider):
    """Default provider: local Ollama (Llama 3.2 / Gemma / installed models)."""

    name = "ollama"

    def __init__(self, settings: Settings) -> None:
        super().__init__(settings)
        self._base_url = settings.ollama_base_url

    def _request_json(self, path: str, payload: dict | None, timeout: float) -> dict:
        url = f"{self._base_url.rstrip('/')}{path}"
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        request = Request(
            url,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST" if data is not None else "GET",
        )
        try:
            with urlopen(request, timeout=timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            detail = ""
            try:
                body = json.loads(exc.read().decode("utf-8"))
                detail = str(body.get("error", "")).strip()
            except Exception:
                pass
            hint = (
                " The configured model may not be installed; fetch it manually "
                "with: ollama pull <model>"
                if exc.code == 404
                else ""
            )
            raise OllamaUnavailableError(
                f"Local Ollama API returned HTTP {exc.code}. {detail}{hint}".strip()
            ) from exc
        except (URLError, TimeoutError, OSError) as exc:
            raise OllamaUnavailableError(
                f"Could not connect to local Ollama at {self._base_url}. "
                "Make sure the Ollama app/server is running "
                "(start Ollama, or run: ollama serve), then try again."
            ) from exc

    @staticmethod
    def _installed_model_names(tags_payload: dict) -> list[str]:
        names = []
        for model in tags_payload.get("models", []) if isinstance(tags_payload, dict) else []:
            if isinstance(model, dict) and model.get("name"):
                names.append(str(model["name"]))
        return names

    def check_status(self) -> dict:
        try:
            payload = self._request_json("/api/tags", None, timeout=5)
        except OllamaUnavailableError as exc:
            return {
                "available": False,
                "ai_provider": self.name,
                "model": self._settings.ollama_model,
                "installed_models": [],
                "message": str(exc),
            }

        installed = self._installed_model_names(payload)
        model_ready = any(
            name == self._settings.ollama_model or name == f"{self._settings.ollama_model}:latest"
            for name in installed
        )
        if model_ready:
            message = f"Local Ollama is running with model '{self._settings.ollama_model}'."
        else:
            message = (
                f"Ollama is running, but model '{self._settings.ollama_model}' is not "
                f"installed. Fetch it manually with: ollama pull {self._settings.ollama_model}"
            )
        return {
            "available": model_ready,
            "ai_provider": self.name,
            "model": self._settings.ollama_model,
            "installed_models": installed,
            "message": message,
        }

    def chat(
        self,
        *,
        message: str,
        language: str,
        model: str | None = None,
    ) -> dict:
        effective_model = (model or self._settings.ollama_model).strip() or self._settings.ollama_model
        payload = {
            "model": effective_model,
            "stream": False,
            "messages": [
                {"role": "system", "content": _SYSTEM_PROMPTS[language]},
                {"role": "user", "content": message},
            ],
            "options": {"temperature": 0.2, "num_ctx": 2048},
        }
        result = self._request_json(
            "/api/chat", payload, timeout=self._settings.ollama_timeout_seconds
        )
        reply = str((result.get("message") or {}).get("content") or "").strip()
        if not reply:
            raise OllamaUnavailableError(
                "The local AI model returned an empty reply. Please try again."
            )
        return {
            "provider": "Ollama (local)",
            "ai_provider": self.name,
            "model": effective_model,
            "language": language,
            "reply": reply,
        }

    def generate_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        model: str | None = None,
    ) -> dict:
        """Structured output via Ollama's JSON mode (format="json").

        Returns the parsed JSON object. Raises OllamaUnavailableError
        when the server/model is unavailable or the reply is not JSON.
        Callers validate the object with Pydantic before trusting it.
        """
        effective_model = (model or self._settings.ollama_model).strip() or self._settings.ollama_model
        payload = {
            "model": effective_model,
            "stream": False,
            "format": "json",
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "options": {"temperature": 0.2, "num_ctx": 4096},
        }
        result = self._request_json(
            "/api/chat", payload, timeout=self._settings.ollama_timeout_seconds
        )
        reply = str((result.get("message") or {}).get("content") or "").strip()
        if not reply:
            raise OllamaUnavailableError(
                "The local AI model returned an empty reply. Please try again."
            )
        try:
            parsed = json.loads(reply)
        except json.JSONDecodeError as exc:
            raise OllamaUnavailableError(
                "The local AI model did not return valid JSON. Please try again."
            ) from exc
        if not isinstance(parsed, dict):
            raise OllamaUnavailableError(
                "The local AI model did not return a JSON object. Please try again."
            )
        return parsed
