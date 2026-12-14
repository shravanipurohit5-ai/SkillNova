"""RAG service: ingest → chunk → embed → FAISS → grounded answer.

Orchestrates extraction, chunking, the local Ollama embedding/LLM client
and the FAISS store. Uploaded files and the index stay on this machine
under the configured local data dir — nothing is sent to a paid API and
no model is downloaded automatically.
"""

import re
import uuid
from functools import lru_cache
from pathlib import Path

from app.core.config import Settings, get_settings
from app.rag.chunking import chunk_pages
from app.rag.exceptions import (
    DocumentTooLargeError,
    InvalidDocumentError,
    NoDocumentsError,
    UnsupportedFileError,
)
from app.rag.extraction import extract_text
from app.rag.ollama_client import OllamaRagClient
from app.rag.prompts import build_user_prompt, not_found_message, system_prompt
from app.rag.vector_store import FaissVectorStore

_ALLOWED_SUFFIXES = {".pdf": "pdf", ".txt": "txt"}
_SAFE_NAME_RE = re.compile(r"[^A-Za-z0-9._ \-]+")


def sanitize_filename(filename: str) -> str:
    """Strip any directory path and unsafe characters from an upload name."""
    name = Path(filename or "").name.strip()
    name = _SAFE_NAME_RE.sub("_", name).strip(" .")
    return name or "document"


class RagService:
    def __init__(self, settings: Settings) -> None:
        if settings.rag_chunk_overlap >= settings.rag_chunk_size:
            raise ValueError(
                "SKILLNOVA_RAG_CHUNK_OVERLAP must be smaller than "
                "SKILLNOVA_RAG_CHUNK_SIZE."
            )
        self._settings = settings
        self._client = OllamaRagClient(settings)
        self._store = FaissVectorStore(
            settings.rag_storage_path, settings.rag_embedding_model
        )

    # -- status ------------------------------------------------------------
    def status(self) -> dict:
        ollama = self._client.check_status()
        return {
            "available": ollama["available"],
            "embedding_model": ollama["embedding_model"],
            "model": ollama["model"],
            "installed_models": ollama["installed_models"],
            "document_count": self._store.document_count,
            "chunk_count": self._store.chunk_count,
            "max_upload_bytes": self._settings.rag_max_upload_bytes,
            "supported_types": ["pdf", "txt"],
            "message": ollama["message"],
        }

    def list_documents(self) -> list[dict]:
        return self._store.list_documents()

    # -- ingest --------------------------------------------------------------
    def ingest(self, filename: str, data: bytes) -> dict:
        """Validate, extract, chunk, embed and index one uploaded document."""
        safe_name = sanitize_filename(filename)
        suffix = Path(safe_name).suffix.lower()
        if suffix not in _ALLOWED_SUFFIXES:
            raise UnsupportedFileError(
                "Only .pdf and .txt study documents are supported."
            )
        if len(data) == 0:
            raise InvalidDocumentError("The uploaded document is empty.")
        if len(data) > self._settings.rag_max_upload_bytes:
            limit_mb = self._settings.rag_max_upload_bytes / (1024 * 1024)
            raise DocumentTooLargeError(
                f"Document is too large (max {limit_mb:g} MB)."
            )
        if suffix == ".pdf" and not data.startswith(b"%PDF-"):
            raise InvalidDocumentError(
                "This file does not look like a valid PDF document."
            )

        pages = extract_text(suffix, data)
        page_count = len(pages) if suffix == ".pdf" else None
        if page_count is not None and all(not text.strip() for _, text in pages):
            raise InvalidDocumentError(
                "No readable text found in this PDF. Scanned/image-only PDFs "
                "are not supported yet."
            )
        if suffix == ".txt" and not pages[0][1].strip():
            raise InvalidDocumentError("The uploaded text document is empty.")

        chunks = chunk_pages(
            pages,
            chunk_size=self._settings.rag_chunk_size,
            overlap=self._settings.rag_chunk_overlap,
        )
        if not chunks:
            raise InvalidDocumentError(
                "No usable text could be extracted from this document."
            )

        # Embed BEFORE mutating the store, so a failed embedding call
        # never leaves half-indexed chunks behind.
        vectors = self._client.embed_texts(
            [chunk.text for chunk in chunks], is_query=False
        )

        document_id = uuid.uuid4().hex
        file_type = _ALLOWED_SUFFIXES[suffix]
        stored_path = self._store.documents_dir / f"{document_id}{suffix}"
        stored_path.write_bytes(data)

        document = {
            "document_id": document_id,
            "document_name": safe_name,
            "file_type": file_type,
            "size_bytes": len(data),
            "page_count": page_count,
            "chunk_count": len(chunks),
        }
        chunk_records = [
            {
                "document_id": document_id,
                "document_name": safe_name,
                "file_type": file_type,
                "page": chunk.page,
                "chunk_index": index,
                "text": chunk.text,
            }
            for index, chunk in enumerate(chunks)
        ]
        try:
            self._store.add_document(document, chunk_records, vectors)
        except Exception:
            stored_path.unlink(missing_ok=True)
            raise
        return document

    def delete_document(self, document_id: str) -> bool:
        deleted = self._store.delete_document(document_id)
        if deleted:
            for suffix in _ALLOWED_SUFFIXES:
                (
                    self._store.documents_dir / f"{document_id}{suffix}"
                ).unlink(missing_ok=True)
        return deleted

    # -- question answering ----------------------------------------------------
    def ask(
        self,
        *,
        question: str,
        language: str = "en",
        top_k: int | None = None,
        model: str | None = None,
    ) -> dict:
        if self._store.chunk_count == 0:
            raise NoDocumentsError(
                "No study documents are available yet. Upload a PDF or TXT "
                "document first, then ask a question about it."
            )
        k = top_k or self._settings.rag_top_k
        query_vector = self._client.embed_texts([question], is_query=True)
        sections = self._store.search(query_vector, k)
        if not sections:
            return {
                "answer": not_found_message(language),
                "provider": "Ollama (local)",
                "model": (model or self._settings.ollama_model).strip()
                or self._settings.ollama_model,
                "embedding_model": self._settings.rag_embedding_model,
                "language": language,
                "sources": [],
            }

        answer = self._client.chat(
            system_prompt=system_prompt(language),
            user_prompt=build_user_prompt(question, sections),
            model=model,
        )
        sources = [
            {
                "document_id": section["document_id"],
                "document_name": section["document_name"],
                "page": section.get("page"),
                "chunk_index": section["chunk_index"],
                "score": section["score"],
                "snippet": section["text"][:300],
            }
            for section in sections
        ]
        return {
            "answer": answer,
            "provider": "Ollama (local)",
            "ai_provider": "ollama",
            "model": (model or self._settings.ollama_model).strip()
            or self._settings.ollama_model,
            "embedding_model": self._settings.rag_embedding_model,
            "language": language,
            "sources": sources,
        }


@lru_cache
def get_rag_service() -> RagService:
    """Process-wide singleton built from the cached app settings."""
    return RagService(get_settings())
