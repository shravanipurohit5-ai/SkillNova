"""Domain errors for the RAG pipeline.

The API layer (``app/api/rag.py``) maps these to HTTP status codes,
mirroring how ``AiProviderUnavailableError`` is handled for ``/ai/chat``.
"""


class RagError(Exception):
    """Base class for RAG errors."""


class UnsupportedFileError(RagError):
    """Upload is not a PDF or TXT file (HTTP 415)."""


class DocumentTooLargeError(RagError):
    """Upload exceeds the configured size limit (HTTP 413)."""


class InvalidDocumentError(RagError):
    """Upload is empty, corrupt, or has no extractable text (HTTP 400)."""


class NoDocumentsError(RagError):
    """A question was asked before any document was uploaded (HTTP 400)."""


class RagUnavailableError(RagError):
    """Local Ollama (LLM or embeddings) is unavailable (HTTP 503)."""
