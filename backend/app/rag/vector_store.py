"""FAISS vector store for document chunks (local persistence only).

Layout inside the configured data dir (``backend/data/rag/`` by default):

- ``index.faiss``   FAISS IndexFlatIP over L2-normalized embeddings
                    (inner product == cosine similarity)
- ``metadata.json`` {"embedding_model", "documents": [...], "chunks": [...]}
- ``documents/``    sanitized copies of uploaded files (kept local)

Chunk order in ``metadata.json`` matches row order in the FAISS index.
The store is process-local behind a lock; there is no database yet.
"""

import json
import logging
import threading
from pathlib import Path

import faiss
import numpy as np

logger = logging.getLogger(__name__)


class FaissVectorStore:
    def __init__(self, data_dir: Path, embedding_model: str) -> None:
        self._data_dir = data_dir
        self._embedding_model = embedding_model
        self._lock = threading.RLock()
        self._chunks: list[dict] = []
        self._documents: dict[str, dict] = {}
        self._index: faiss.IndexFlatIP | None = None
        self._dim: int | None = None
        self._data_dir.mkdir(parents=True, exist_ok=True)
        self._load()

    # -- paths -----------------------------------------------------------
    @property
    def _index_path(self) -> Path:
        return self._data_dir / "index.faiss"

    @property
    def _metadata_path(self) -> Path:
        return self._data_dir / "metadata.json"

    @property
    def documents_dir(self) -> Path:
        path = self._data_dir / "documents"
        path.mkdir(parents=True, exist_ok=True)
        return path

    # -- persistence -------------------------------------------------------
    def _load(self) -> None:
        if not self._metadata_path.exists() or not self._index_path.exists():
            return
        try:
            payload = json.loads(self._metadata_path.read_text(encoding="utf-8"))
            if payload.get("embedding_model") != self._embedding_model:
                logger.warning(
                    "RAG index was built with embedding model %r; configured "
                    "model is %r. Starting with an empty index (re-upload "
                    "documents to rebuild it).",
                    payload.get("embedding_model"),
                    self._embedding_model,
                )
                return
            self._chunks = list(payload.get("chunks", []))
            self._documents = {
                doc["document_id"]: doc for doc in payload.get("documents", [])
            }
            self._index = faiss.read_index(str(self._index_path))
            self._dim = self._index.d
            if self._index.ntotal != len(self._chunks):
                logger.warning(
                    "RAG index/metadata mismatch (%d vectors vs %d chunks); "
                    "starting empty.", self._index.ntotal, len(self._chunks),
                )
                self._chunks, self._documents, self._index, self._dim = [], {}, None, None
        except Exception:
            logger.exception("Could not load RAG index; starting empty.")
            self._chunks, self._documents, self._index, self._dim = [], {}, None, None

    def _save_locked(self) -> None:
        if self._index is None:
            for path in (self._index_path, self._metadata_path):
                path.unlink(missing_ok=True)
            return
        faiss.write_index(self._index, str(self._index_path))
        payload = {
            "embedding_model": self._embedding_model,
            "documents": list(self._documents.values()),
            "chunks": self._chunks,
        }
        self._metadata_path.write_text(
            json.dumps(payload, ensure_ascii=False), encoding="utf-8"
        )

    # -- operations ----------------------------------------------------------
    def add_document(
        self, document: dict, chunks: list[dict], vectors: np.ndarray
    ) -> None:
        """Append one document's chunks/vectors and persist. Caller embeds first."""
        with self._lock:
            if vectors.shape[0] != len(chunks):
                raise ValueError("Chunk/vector count mismatch.")
            if self._dim is None:
                self._dim = int(vectors.shape[1])
                self._index = faiss.IndexFlatIP(self._dim)
            elif int(vectors.shape[1]) != self._dim:
                raise ValueError(
                    "Embedding dimension does not match the existing index; "
                    "delete the stored documents or use the same embedding model."
                )
            self._index.add(vectors)
            self._chunks.extend(chunks)
            self._documents[document["document_id"]] = document
            self._save_locked()

    def delete_document(self, document_id: str) -> bool:
        with self._lock:
            if document_id not in self._documents:
                return False
            keep = [
                i for i, chunk in enumerate(self._chunks)
                if chunk["document_id"] != document_id
            ]
            if self._index is not None and keep:
                vectors = self._index.reconstruct_n(0, self._index.ntotal)
                new_index = faiss.IndexFlatIP(self._dim)
                new_index.add(np.ascontiguousarray(vectors[keep], dtype="float32"))
            elif keep:
                new_index = self._index
            else:
                new_index, self._dim = None, None
            self._index = new_index
            self._chunks = [self._chunks[i] for i in keep]
            self._documents.pop(document_id, None)
            self._save_locked()
            return True

    def search(self, query_vector: np.ndarray, top_k: int) -> list[dict]:
        """Return up to ``top_k`` chunks (with ``score``) nearest the query."""
        with self._lock:
            if self._index is None or self._index.ntotal == 0 or top_k <= 0:
                return []
            k = min(top_k, self._index.ntotal)
            scores, indices = self._index.search(
                np.ascontiguousarray(query_vector, dtype="float32"), k
            )
            results = []
            for score, idx in zip(scores[0], indices[0]):
                if idx < 0 or idx >= len(self._chunks):
                    continue
                chunk = dict(self._chunks[int(idx)])
                chunk["score"] = round(float(score), 4)
                results.append(chunk)
            return results

    # -- introspection ---------------------------------------------------------
    @property
    def chunk_count(self) -> int:
        return len(self._chunks)

    @property
    def document_count(self) -> int:
        return len(self._documents)

    def list_documents(self) -> list[dict]:
        with self._lock:
            counts: dict[str, int] = {}
            for chunk in self._chunks:
                counts[chunk["document_id"]] = counts.get(chunk["document_id"], 0) + 1
            return [
                {**doc, "chunk_count": counts.get(doc["document_id"], 0)}
                for doc in self._documents.values()
            ]
