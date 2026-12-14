"""SkillNova RAG: local document question answering.

Upload PDF/TXT study documents → extract text → chunk → embed with the
installed local Ollama embedding model (``nomic-embed-text``) → store in
FAISS → retrieve relevant chunks → answer with the configured local
Ollama LLM (``llama3.2``), citing document names/pages. Free and local
only: no paid APIs, no automatic model downloads. See README.md here.
"""

from app.rag.service import RagService, get_rag_service

__all__ = ["RagService", "get_rag_service"]
