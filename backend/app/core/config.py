"""Application configuration.

Values can be overridden with environment variables prefixed with
``SKILLNOVA_`` (e.g. ``SKILLNOVA_ENVIRONMENT``, ``SKILLNOVA_CORS_ORIGINS``).
No secrets are stored in code; a local ``.env`` file (git-ignored) may be
used instead. Keep ``.env`` out of version control.
"""

from functools import lru_cache
from pathlib import Path

from typing import Literal

from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_BACKEND_DIR / ".env",
        env_prefix="SKILLNOVA_",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    app_name: str = "SkillNova AI"
    tagline: str = "Discover. Learn. Build. Upgrade."
    environment: str = "development"
    # Local React (Vite) development origins only.
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5175",
        "http://127.0.0.1:5175",
    ]
    # Note: the YouTube Tutorial Finder generates YouTube Search URLs
    # only — it needs no API key or paid service (see app/services/
    # youtube_service.py).
    # Local AI via Ollama (free, runs on this machine — no API keys).
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "llama3.2"
    ollama_timeout_seconds: int = 120
    # AI provider selection: "ollama" (default, local/free) or "gemini"
    # (future stub — inactive, makes no API calls; see app/ai/).
    ai_provider: Literal["ollama", "gemini"] = "ollama"

    # RAG (app/rag/): document Q&A with FAISS + local Ollama embeddings.
    # The embedding model must already be installed locally (no automatic
    # downloads): nomic-embed-text is the default installed model.
    rag_embedding_model: str = "nomic-embed-text"
    # Upload limits / chunking (sizes are characters, not tokens).
    rag_max_upload_bytes: int = 10 * 1024 * 1024
    rag_chunk_size: int = 1000
    rag_chunk_overlap: int = 150
    rag_top_k: int = 4
    # Local-only storage for uploaded files + the FAISS index. Empty means
    # the default ``backend/data/rag/`` folder (git-ignored). Override with
    # SKILLNOVA_RAG_DATA_DIR for tests or another local folder.
    rag_data_dir: str = ""

    # Database (app/database/ + app/models/): SQLAlchemy URL. Empty means
    # a local SQLite file at backend/data/skillnova.db. Set
    # SKILLNOVA_DATABASE_URL=postgresql+psycopg://... in a later phase to
    # use PostgreSQL without code changes.
    database_url: str = ""
    # Auth (app/auth/): HS256 JWT signing secret — backend env ONLY, never
    # in frontend code. The fallback below is for local development only;
    # always set SKILLNOVA_AUTH_SECRET_KEY outside local dev.
    auth_secret_key: str = "skillnova-dev-only-secret-change-me"
    auth_token_expire_minutes: int = 60
    auth_remember_token_expire_days: int = 7
    # Password-reset email delivery (app/auth/email.py).
    # "none" (default): no email is sent and the UI says so honestly.
    # "console": appends the email (with reset link) to a local log file —
    # DEVELOPMENT ONLY. "smtp": real delivery via the settings below.
    email_backend: str = "none"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from_email: str = "no-reply@skillnova.local"
    smtp_use_tls: bool = True
    password_reset_frontend_url: str = "http://localhost:5175"
    password_reset_expire_minutes: int = 30
    # Local file for the "console" email backend (default below).
    email_console_file: str = ""

    # n8n automation (app/automation/): webhook URL + optional shared
    # secret are backend-env ONLY (never sent to the frontend). Empty URL
    # means "not configured" — status/test endpoints then report that
    # honestly instead of pretending a connection exists.
    n8n_webhook_url: str = ""
    n8n_webhook_secret: str = ""
    n8n_timeout_seconds: int = 10

    @field_validator("ai_provider", mode="before")
    @classmethod
    def _normalize_ai_provider(cls, value):
        return value.strip().lower() if isinstance(value, str) else value

    # Future Gemini settings (backend .env ONLY — never in frontend code,
    # never required now, and never used until a future integration phase).
    gemini_api_key: str | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "GEMINI_API_KEY", "GOOGLE_API_KEY", "SKILLNOVA_GEMINI_API_KEY"
        ),
    )
    gemini_model: str = "gemini-flash-latest"

    @property
    def gemini_configured(self) -> bool:
        return bool(self.gemini_api_key and self.gemini_api_key.strip())

    @property
    def resolved_database_url(self) -> str:
        if self.database_url.strip():
            return self.database_url.strip()
        db_path = _BACKEND_DIR / "data" / "skillnova.db"
        return f"sqlite:///{db_path.as_posix()}"

    @property
    def resolved_email_console_file(self) -> Path:
        if self.email_console_file.strip():
            return Path(self.email_console_file).expanduser()
        return _BACKEND_DIR / "data" / "emails.log"

    @property
    def rag_storage_path(self) -> Path:
        if self.rag_data_dir.strip():
            return Path(self.rag_data_dir).expanduser()
        return _BACKEND_DIR / "data" / "rag"


@lru_cache
def get_settings() -> Settings:
    return Settings()
