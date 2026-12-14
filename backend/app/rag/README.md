# SkillNova RAG — local document question answering

Free, Python-only RAG module for asking questions about study documents.
Everything runs on this machine: **no paid APIs, no automatic model
downloads**. Documents and the vector index stay local.

## How it works

```
upload PDF/TXT ─► extract text (PyPDF / UTF-8)
              ─► chunk (~1000 chars, 150 overlap, page-aware)
              ─► embed with Ollama ``nomic-embed-text`` (already installed)
              ─► FAISS index (backend/data/rag/, git-ignored)
question ───────► embed question ─► FAISS top-k ─► grounded prompt
              ─► answer from Ollama ``llama3.2`` + cited sources
```

The LLM is instructed to answer **only from the retrieved excerpts** and
to say it could not find the answer in the uploaded documents otherwise.

## Prerequisites (checked on this machine)

- Ollama running locally with these models already installed:
  `llama3.2:latest` and `nomic-embed-text:latest`
  (`ollama list`). If a model is missing, fetch it manually once:
  `ollama pull llama3.2` / `ollama pull nomic-embed-text` — the app never
  pulls models by itself.
- Python deps from `backend/requirements.txt` (`faiss-cpu`, `pypdf`,
  `python-multipart` are added for this module).

## Run

```powershell
cd D:\SkillNova\backend
.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --host 127.0.0.1 --port 8002
```

## Endpoints (Swagger UI at http://127.0.0.1:8002/docs)

| Endpoint | Description |
|---|---|
| `POST /rag/documents` | Upload `.pdf`/`.txt` (multipart `file`, max 10 MB) → `document_id`, `chunk_count`, … |
| `GET /rag/documents` | List uploaded documents |
| `GET /rag/status` | Ollama models available + document/chunk counts |
| `POST /rag/ask` | `{"question": "...", "language": "en\|mr\|hi", "top_k": 4}` → answer + `sources[]` (`document_name`, `page`, `score`, `snippet`) |
| `DELETE /rag/documents/{document_id}` | Remove a document and its chunks |

Example:

```powershell
curl.exe -F "file=@notes.txt" http://127.0.0.1:8002/rag/documents
curl.exe -X POST http://127.0.0.1:8002/rag/ask -H "Content-Type: application/json" `
  -d '{"question":"What is photosynthesis?"}'
```

Validation errors use the shared backend format
(`{"success": false, "error": {...}}`): unsupported type → 415,
too large → 413, empty/corrupt/no-text → 400, Ollama unavailable → 503.

## Configuration (`SKILLNOVA_` env vars, `app/core/config.py`)

| Variable | Default |
|---|---|
| `SKILLNOVA_RAG_EMBEDDING_MODEL` | `nomic-embed-text` |
| `SKILLNOVA_OLLAMA_MODEL` | `llama3.2` |
| `SKILLNOVA_RAG_MAX_UPLOAD_BYTES` | `10485760` (10 MB) |
| `SKILLNOVA_RAG_CHUNK_SIZE` / `SKILLNOVA_RAG_CHUNK_OVERLAP` | `1000` / `150` |
| `SKILLNOVA_RAG_TOP_K` | `4` |
| `SKILLNOVA_RAG_DATA_DIR` | `backend/data/rag/` |

## Layout

- `extraction.py` — PDF/TXT text extraction (page-aware for PDFs)
- `chunking.py` — overlapping chunk splitter
- `ollama_client.py` — embeddings + chat via local Ollama (stdlib HTTP)
- `vector_store.py` — FAISS IndexFlatIP + local JSON metadata persistence
- `service.py` — ingest/ask orchestration and validation
- `prompts.py` — grounded (en/mr/hi) answer prompts
- `exceptions.py` — domain errors mapped to HTTP codes in `app/api/rag.py`

Limitations (initial module): scanned/image-only PDFs yield no text and
are rejected with a clear message; the index is single-process local
storage (no database/user accounts yet).
