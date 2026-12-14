"""Local Ollama client for RAG: embeddings + grounded answers.

Stdlib urllib only (same pattern as ``app/ai/ollama_provider.py``).
Models are NEVER downloaded automatically: a missing model surfaces as
RagUnavailableError with a manual ``ollama pull <model>`` hint.
Embeddings reuse the already-installed ``nomic-embed-text`` model and
answers use the configured ``llama3.2`` model — no paid APIs.
"""

import json
import logging
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import numpy as np

from app.core.config import Settings
from app.rag.exceptions import RagUnavailableError

logger = logging.getLogger(__name__)


class OllamaRagClient:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._base_url = settings.ollama_base_url.rstrip("/")

    # -- low-level HTTP -------------------------------------------------
    def _request_json(self, path: str, payload: dict | None, timeout: float) -> dict:
        url = f"{self._base_url}{path}"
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
            raise RagUnavailableError(
                f"Local Ollama API returned HTTP {exc.code}. {detail}{hint}".strip()
            ) from exc
        except (URLError, TimeoutError, OSError) as exc:
            raise RagUnavailableError(
                f"Could not connect to local Ollama at {self._base_url}. "
                "Make sure the Ollama app/server is running "
                "(start Ollama, or run: ollama serve), then try again."
            ) from exc

    # -- status ----------------------------------------------------------
    def check_status(self) -> dict:
        try:
            payload = self._request_json("/api/tags", None, timeout=5)
        except RagUnavailableError as exc:
            return {
                "available": False,
                "embedding_model": self._settings.rag_embedding_model,
                "model": self._settings.ollama_model,
                "installed_models": [],
                "message": str(exc),
            }
        installed = [
            str(model["name"])
            for model in payload.get("models", [])
            if isinstance(model, dict) and model.get("name")
        ]

        def _ready(name: str) -> bool:
            return name in installed or f"{name}:latest" in installed

        embed_ready = _ready(self._settings.rag_embedding_model)
        llm_ready = _ready(self._settings.ollama_model)
        if embed_ready and llm_ready:
            message = (
                f"Local Ollama ready: embeddings '{self._settings.rag_embedding_model}' "
                f"and LLM '{self._settings.ollama_model}' are installed."
            )
        else:
            missing = []
            if not embed_ready:
                missing.append(self._settings.rag_embedding_model)
            if not llm_ready:
                missing.append(self._settings.ollama_model)
            pulls = "; ".join(f"ollama pull {name}" for name in missing)
            message = f"Ollama is running, but model(s) not installed: {', '.join(missing)}. Fetch manually with: {pulls}"
        return {
            "available": embed_ready and llm_ready,
            "embedding_model": self._settings.rag_embedding_model,
            "model": self._settings.ollama_model,
            "installed_models": installed,
            "message": message,
        }

    # -- embeddings --------------------------------------------------------
    def embed_texts(self, texts: list[str], *, is_query: bool) -> np.ndarray:
        """Embed texts with the installed local embedding model.

        ``nomic-embed-text`` expects a ``search_query:`` / ``search_document:``
        prefix for retrieval; prefixes are applied here only (stored chunk
        text stays clean). Returns L2-normalized float32 vectors so FAISS
        inner-product search equals cosine similarity.
        """
        if not texts:
            return np.empty((0, 0), dtype="float32")
        prefix = "search_query: " if is_query else "search_document: "
        inputs = [f"{prefix}{text}" for text in texts]
        payload = {
            "model": self._settings.rag_embedding_model,
            "input": inputs,
        }
        result = self._request_json(
            "/api/embed", payload, timeout=self._settings.ollama_timeout_seconds
        )
        raw = result.get("embeddings") or []
        if len(raw) != len(texts):
            raise RagUnavailableError(
                "The local embedding model returned an unexpected number of embeddings."
            )
        vectors = np.asarray(raw, dtype="float32")
        if vectors.ndim != 2 or vectors.shape[1] == 0:
            raise RagUnavailableError("The local embedding model returned empty embeddings.")
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        return (vectors / norms).astype("float32")

    # -- answer generation ---------------------------------------------------
    def chat(self, *, system_prompt: str, user_prompt: str, model: str | None = None) -> str:
        effective_model = (
            (model or self._settings.ollama_model).strip() or self._settings.ollama_model
        )
        payload = {
            "model": effective_model,
            "stream": False,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "options": {"temperature": 0.2, "num_ctx": 2048},
        }
        result = self._request_json(
            "/api/chat", payload, timeout=self._settings.ollama_timeout_seconds
        )
        reply = str((result.get("message") or {}).get("content") or "").strip()
        if not reply:
            raise RagUnavailableError(
                "The local AI model returned an empty reply. Please try again."
            )
        return reply
