"""Request/response contracts for the document Q&A (RAG) endpoints."""

from pydantic import BaseModel, Field, field_validator

from app.schemas.ai import AiLanguage


class DocumentUploadResponse(BaseModel):
    document_id: str
    document_name: str
    file_type: str
    size_bytes: int
    page_count: int | None = None
    chunk_count: int


class DocumentSummary(BaseModel):
    document_id: str
    document_name: str
    file_type: str
    size_bytes: int
    page_count: int | None = None
    chunk_count: int


class RagStatusResponse(BaseModel):
    available: bool
    embedding_model: str
    model: str
    installed_models: list[str]
    document_count: int
    chunk_count: int
    max_upload_bytes: int
    supported_types: list[str]
    message: str


class RagAskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    language: AiLanguage = "en"
    top_k: int | None = Field(default=None, ge=1, le=10)
    # Optional override of the configured local Ollama model.
    model: str | None = Field(default=None, max_length=100)

    @field_validator("question")
    @classmethod
    def _question_not_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Question must not be blank.")
        return cleaned


class RagSource(BaseModel):
    document_id: str
    document_name: str
    # PDF page (1-based); null for TXT documents.
    page: int | None = None
    chunk_index: int
    score: float
    snippet: str


class RagAskResponse(BaseModel):
    answer: str
    provider: str
    ai_provider: str = "ollama"
    model: str
    embedding_model: str
    language: AiLanguage
    sources: list[RagSource]
