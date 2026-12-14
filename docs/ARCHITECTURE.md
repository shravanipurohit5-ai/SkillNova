# SkillNova AI — Architecture Plan

> **Language decision (binding for all future work):** All backend,
> machine-learning, data-processing, and AI code is written in **Python**.
> The frontend (React + Vite) is presentation-only. Node.js/JavaScript is
> never used for backend logic, ML, or AI processing.
>
> **Cost decision (binding):** SkillNova AI uses **free, open-source
> technologies only**. Paid Gemini API, paid OpenAI API, paid
> subscriptions, and any service requiring payment are **not used**.
> AI provider selection (`SKILLNOVA_AI_PROVIDER`, default `ollama`)
> lives in `backend/app/ai/` — Ollama is active; a Gemini provider
> exists only as an **inactive stub** (no calls, no key required) for a
> possible future phase behind a backend-only `.env` key. Nothing paid
> is ever called automatically.
> AI runs locally via **Ollama** (Llama 3.2 / Gemma, embeddings via
> `nomic-embed-text`), vector search uses **FAISS**, agents use
> **LangGraph (Python)**, ML stays in **Scikit-learn**, and tutorials
> use generated **YouTube Search URLs** (no API key).

## 1. Technology decisions

| Layer | Technology | Language |
|---|---|---|
| Frontend | React + Vite (+ Tailwind CSS in a later phase) | JavaScript (browser UI only) |
| Backend | FastAPI + Uvicorn | Python |
| Machine Learning | Scikit-learn | Python |
| Data processing | Pandas + NumPy | Python |
| AI models | Ollama locally — Llama 3.2 (default) / Gemma; embeddings via `nomic-embed-text` | Python |
| RAG | Python RAG pipeline in `backend/app/rag/` with **FAISS** vector search | Python |
| AI agents | LangGraph (Python) | Python |
| Database | PostgreSQL (accessed from Python via SQLAlchemy/Alembic when added) | Python |

## 2. Language boundary rules

1. **Frontend (JavaScript/JSX)** may only: render UI, routing, forms,
   charts, i18n strings, and call the backend over HTTP via the
   centralized `frontend/src/services/api.js`.
2. **No ML/AI processing in JavaScript** — no recommendation scoring,
   embeddings, classification, prompt/RAG logic, or agent logic in the
   frontend. The frontend sends requests and displays results.
3. **No Node.js backend** — Vite is a dev/build tool only; there is no
   Node server, Express app, or JS business logic.
4. **All intelligence lives in Python modules** under `backend/app/`
   (`ml/`, `rag/`, `agents/`), orchestrated by FastAPI `services/` and
   exposed through `api/` routes.
5. **Multilingual AI responses** (English/Marathi/Hindi) are generated in
   Python prompts in the backend; the frontend only sends the selected
   language and renders the reply.
6. **Every implementation step is explained** before/with the change,
   in small approved phases. Existing working code is preserved.

## 3. Current state (verified by inspection)

Completed and working — **preserved as-is, not rewritten**:

- **Frontend (Phase 1):** React + Vite (JavaScript) homepage in
  `frontend/` — Navbar (Home, Projects, Tutorials, TechPulse,
  AI Assistant), hero, feature grid; dev server on port **5175**.
- **Backend (Phase 2):** Python FastAPI in `backend/app/` —
  `GET /` root endpoint, `GET /health` health endpoint, env-based
  settings in `core/config.py`, structured JSON error handling in
  `core/exceptions.py`, CORS for the local frontend; server on port **8002**.
  Dependencies (`backend/requirements.txt`): `fastapi`, `uvicorn[standard]`,
  `pydantic-settings`, `pandas`, `numpy`, `scikit-learn`.
- **Integration (Phase 3):** `frontend/src/services/api.js` +
  `useBackendHealth` hook + `BackendStatus` component display live
  backend health with loading/online/offline states.
- **ML recommendations:** `backend/app/ml/` recommender (Pandas/NumPy +
  Scikit-learn TF-IDF/cosine) behind `POST /recommendations/projects`,
  results computed from a clearly-labelled SAMPLE dataset; frontend
  Project Discovery section connected.
- **Tutorials:** `backend/app/services/youtube_service.py` generates
  YouTube Search URLs (en/mr/hi, difficulty-aware) — no API key.
- **Local AI tools present on this machine (verified):** Ollama
  `0.40.22` with `llama3.2` (2.0 GB), `gemma` (5.0 GB), and
  `nomic-embed-text` (274 MB) models already downloaded. Python
  `faiss`/`langgraph`/`ollama` clients are **not yet installed** and
  will be added only in their implementation phases. `psql` is not
  installed; Docker CLI is available for a future PostgreSQL container.
- **Reserved, currently empty:** `backend/app/rag/`,
  `backend/app/agents/`, `backend/app/models/`, `backend/app/database/`,
  `datasets/`, `models/{recommendation,classification,evaluation}/`,
  `tests/`. RAG/agents/DB code will be added in Python during later
  phases (Ollama + FAISS + LangGraph + PostgreSQL).

## 4. Target architecture

```
┌──────────────────────────── React + Vite (JavaScript, port 5175) ────────────────────────────┐
│  Pages / components / hooks / i18n (en · mr · hi) / services/api.js  — presentation only     │
└───────────────────────────────▲─────────────────────── HTTP/JSON ──────────────────────────────┘
                                │  GET /health, /projects, /assistant, ... (CORS: 5175 → 8002)
┌──────────────────────────── Python + FastAPI (port 8002) ────────────────────────────────────┐
│  app/api/        routes (thin HTTP handlers)                                                 │
│  app/services/   business logic orchestration                                                  │
│  app/schemas/    Pydantic request/response contracts                                           │
│  app/core/       settings (env, no secrets), security, logging, error handling                 │
│  app/models/     SQLAlchemy models  ──►  PostgreSQL                                            │
│  app/database/   engine/session/Alembic migrations                                             │
│  app/ml/         scikit-learn recommender, semantic search, classifier, similarity             │
│  app/rag/        Python RAG: ingest → chunk → embed (Ollama) → retrieve → prompt               │
│  app/agents/     LangGraph (Python) multi-step agent graphs                                    │
└───────────────┬──────────────────┬──────────────────┬────────────────────┬───────────────────┘
                │                  │                  │                    │
          PostgreSQL          Ollama (local)    datasets/ (raw data)   models/ (artifacts:
          (app data)          LLM + embeddings  Python/Pandas reads    trained models, metrics)
```

## 5. Python module map (future phases)

| Module | Language | Planned libraries | Responsibility |
|---|---|---|---|
| `backend/app/api/` | Python | FastAPI | HTTP routes only; delegate to services |
| `backend/app/services/` | Python | — | Orchestrate DB + ML + RAG/agents per feature |
| `backend/app/ai/` | Python | Ollama (active), Gemini (inactive stub) | Provider interface + factory; default `ollama`, future `gemini` behind backend-only `.env` key, never frontend |
| `backend/app/ml/` | Python | scikit-learn, Pandas, NumPy | Content-based recommender (TF-IDF/cosine), semantic search over embeddings, text classification, project similarity, adaptive-quiz scoring helpers |
| `backend/app/rag/` | Python | Ollama (local Llama 3.2/Gemma + `nomic-embed-text`), FAISS | Knowledge-base ingestion, chunking, embedding, FAISS retrieval, prompt assembly (en/mr/hi) for the AI Learning Assistant |
| `backend/app/agents/` | Python | LangGraph | Multi-step agents for Project Builder and Upgrade Intelligence workflows |
| `backend/app/models/` + `database/` | Python | SQLAlchemy, Alembic, psycopg | PostgreSQL models, sessions, migrations |
| `backend/app/core/` | Python | pydantic-settings | Env configuration (no secrets in code), CORS, auth/security, logging, errors |
| `datasets/` | data | Pandas-readable files/metadata | Curated dataset references for projects (facts with sources, no fake "live" data) |
| `models/` | artifacts | joblib-compatible files | Trained model artifacts + evaluation reports produced by Python training code |
| `tests/` | Python | pytest (when added) | Backend/ML unit + API integration tests |

Rule: training/evaluation code and inference code both live in Python
(`backend/app/ml/`, notebooks only for prototyping — never imported by
the JavaScript frontend); trained artifacts are loaded by Python at
runtime from `models/`.

## 6. Feature → Python implementation sketch

| Feature | Where it will live (Python) |
|---|---|
| Project discovery + recommendations | `api/` → `services/` → `ml/` recommender + PostgreSQL catalog |
| YouTube tutorial search | Python `youtube_service` generates YouTube Search URLs from topic/language/difficulty — no YouTube Data API, no scraping; results provided by YouTube Search in a new tab |
| AI Learning Assistant | `rag/` (FAISS retrieval over `nomic-embed-text` embeddings) + local Ollama LLM (Llama 3.2/Gemma) via Python, multilingual prompts — no paid API |
| Project Builder / Upgrades | `agents/` LangGraph graphs (Python), structured outputs validated with Pydantic schemas |
| Skill assessment | Quiz engine in services; adaptive next-step logic in `ml/` |
| TechPulse summaries | Scheduled Python ingestion + Ollama summarization |

## 7. Dependency governance

- **Python dependencies** are declared only in `backend/requirements.txt`,
  pinned per phase as each feature lands (Scikit-learn/NumPy/Pandas when
  ML starts; LangGraph/vector-store only when RAG/agents start).
- **JavaScript dependencies** stay confined to `frontend/package.json`
  (UI/build tooling only).
- No library is added before its phase; nothing is installed without
  explanation and approval. **Installed tools are checked first**
  (CLI version, local models, Python import availability).
- **Free/open-source only:** no paid Gemini/OpenAI APIs, subscriptions,
  or payment-gated services. AI = local Ollama (+ FAISS/LangGraph);
  if a capability would require payment, it is redesigned around a
  local/open alternative (e.g. YouTube Search URLs instead of an API).

### Local hardware requirements (Ollama inference)

| Tier | RAM | GPU | Expected experience |
|---|---|---|---|
| Minimum | 8 GB | none (CPU) | Llama 3.2 3B (Q4, ~2 GB) runs, slow tokens; embeddings fine; keep context small, one model loaded at a time |
| Recommended | 16 GB | optional (6 GB+ VRAM speeds up) | Comfortable Llama 3.2 3B/8B + Gemma 4B-class models, FAISS + PostgreSQL (Docker) concurrently |
| This machine (verified) | 7.2 GB, Ryzen 5 7520U (4 cores), integrated Radeon (~0.5 GB VRAM), ~100 GB free disk | integrated only | **Llama 3.2 3B on CPU is the pragmatic default** (already downloaded); Gemma (5 GB) is usable occasionally but heavy alongside browser/Postgres — prefer one model at a time, `num_ctx` ≈ 2048, short `keep_alive` so models unload. `nomic-embed-text` (274 MB) is lightweight. A RAM upgrade to 16 GB is the single most valuable upgrade; a discrete GPU is optional, not required. |

## 8. Phased order going forward

1. ✅ Done & preserved: frontend shell → FastAPI core → integration →
   Scikit-learn recommender (`ml/`) → YouTube Search-link tutorials.
2. Next: database layer in Python (PostgreSQL via Docker +
   SQLAlchemy models for users/projects) behind the existing routes pattern.
3. Then local AI in Python: RAG assistant (`rag/` + Ollama
   Llama 3.2/Gemma + FAISS + `nomic-embed-text`), agents (`agents/`
   LangGraph), TechPulse — each as a separate explained, tested phase,
   installing only the missing Python clients (`ollama`, `faiss-cpu`,
   `langgraph`) in that phase after re-checking what's installed.

## 9. Non-goals for this update

- No rewriting of the working React homepage or FastAPI core.
- No new code, packages, or folders beyond this plan document.
- No secrets/API keys in code or docs (configuration stays env-based);
  no paid APIs/services of any kind.
- No packages installed by this architecture update (tools were only
  inventoried: Ollama + models present; `faiss`/`langgraph`/`ollama`
  Python clients and PostgreSQL are future-phase installs).
