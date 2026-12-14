"""Request/response contracts for the local AI Learning Assistant."""

from typing import Literal

from pydantic import BaseModel, Field, field_validator

AiLanguage = Literal["en", "mr", "hi"]


class AiChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    language: AiLanguage = "en"
    # Optional override of the configured local Ollama model.
    model: str | None = Field(default=None, max_length=100)

    @field_validator("message")
    @classmethod
    def _message_not_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Message must not be blank.")
        return cleaned


class AiChatResponse(BaseModel):
    provider: str
    ai_provider: Literal["ollama", "gemini"]
    model: str
    language: AiLanguage
    reply: str


class AiStatusResponse(BaseModel):
    available: bool
    ai_provider: Literal["ollama", "gemini"]
    model: str
    installed_models: list[str]
    message: str
