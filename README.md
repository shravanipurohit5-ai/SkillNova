# SkillNova AI

**Tagline:** Discover. Learn. Build. Upgrade.

An AI-powered learning and project development platform for school students,
college students, engineering students, and beginners learning programming
and AI/ML. Planned languages: English, Marathi, and Hindi.

## Status

In progress — Phases 1–3 are complete and working: React + Vite homepage
(frontend, port 5175), Python FastAPI backend with `GET /` and
`GET /health`, CORS and structured error handling (backend, port 8002),
and frontend↔backend integration with live health-status display.
ML/AI modules are not implemented yet; their Python folders
(`backend/app/ml/`, `rag/`, `agents/`) are reserved and empty.
See `docs/ARCHITECTURE.md` for the binding architecture plan.
Development proceeds in small, approved phases.

## Project Structure

```
SkillNovaAI/
├── frontend/              # React + Vite + Tailwind CSS frontend
├── backend/
│   └── app/
│       ├── api/           # API route handlers
│       ├── models/        # Database models
│       ├── schemas/       # Request/response schemas
│       ├── database/      # Database configuration and session handling
│       ├── services/      # Business logic layer
│       ├── ml/            # Machine learning features (recommendation,
│       │                  #   search, classification, similarity)
│       ├── agents/        # AI agents (LangGraph)
│       ├── rag/           # RAG pipeline for the learning assistant
│       └── core/          # Configuration, security, logging
├── datasets/              # Dataset files and dataset metadata
├── models/
│   ├── recommendation/    # Trained recommendation artifacts
│   ├── classification/    # Trained classification artifacts
│   └── evaluation/        # Evaluation reports and metrics
├── docs/                  # Documentation (roadmap, architecture, API)
├── tests/                 # Automated tests
└── README.md
```

## Planned Technology Stack

- **Frontend:** React + Vite + Tailwind CSS (JavaScript — presentation only)
- **Backend:** Python + FastAPI
- **Database:** PostgreSQL (accessed from Python)
- **Machine Learning:** Python + Scikit-learn, Pandas, NumPy
- **AI (local, free):** Ollama (Llama 3.2 / Gemma + `nomic-embed-text` embeddings), FAISS (Python RAG), LangGraph (Python); future Gemini provider stub (inactive, backend key only)
- **Integrations:** YouTube Search links generated in Python (no API key, no scraping); GitHub API (future, called from Python)

**Language rule:** all backend, ML, data-processing and AI code is
Python, kept in separate Python modules under `backend/app/`
(`ml/`, `rag/`, `agents/`). No Node.js backend logic and no
JavaScript ML/AI processing. See `docs/ARCHITECTURE.md`.

**Cost rule:** free and open-source technologies only — no paid
Gemini/OpenAI APIs, subscriptions, or payment-gated services. AI runs
locally with Ollama; ML recommendations use Scikit-learn.

## Development Approach

- Professional, modern, responsive UI
- Clean, modular architecture
- Secure authentication and proper error handling
- No fake data presented as real live information
- No paid APIs/services; any local configuration/secrets stay in environment variables (never committed)
