# SkillNova AI — Backend

FastAPI backend for SkillNova AI (*Discover. Learn. Build. Upgrade.*).

Current scope (initial backend): `GET /` root endpoint, `GET /health`
health-check endpoint, CORS for the local React frontend, and structured
JSON error handling. No database, AI, or ML features yet.

## Prerequisites

- Python 3.11 or newer (developed/verified with Python 3.14)
- No API keys or secrets are required for this initial backend

## Setup (Windows PowerShell)

```powershell
cd D:\SkillNova\backend

# 1. Create and activate a virtual environment (local to backend/)
python -m venv .venv
.venv\Scripts\Activate.ps1

# 2. Install the minimal dependencies
python -m pip install -r requirements.txt
```

> If PowerShell blocks script activation, run once:
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, then retry step 1.

## Run

```powershell
# From the backend/ folder, with the virtual environment activated:
uvicorn app.main:app --reload --host 127.0.0.1 --port 8002
```

Endpoints:

| Endpoint | Description |
|---|---|
| `GET http://127.0.0.1:8002/` | Root info (`service`, `message`, `tagline`) |
| `GET http://127.0.0.1:8002/health` | Health check (`status`, `service`, `environment`) |
| `GET http://127.0.0.1:8002/docs` | Interactive OpenAPI/Swagger documentation |

Stop the server with `Ctrl+C`, then leave the environment with `deactivate`.

## CORS

Allowed origins default to the local Vite dev server:
`http://localhost:5175` and `http://127.0.0.1:5175`.
Override with the `SKILLNOVA_CORS_ORIGINS` environment variable
(JSON list) if the frontend runs elsewhere. See `app/core/config.py`.

## Configuration & secrets

- Settings live in `app/core/config.py` and are loaded via
  `pydantic-settings` from environment variables prefixed with
  `SKILLNOVA_` (e.g. `SKILLNOVA_ENVIRONMENT=development`).
- An optional local `.env` file in this folder is supported and is
  git-ignored. **Never commit real secrets.**

## Project layout

```
backend/
├── requirements.txt
├── README.md
└── app/
    ├── main.py               # App factory, CORS, router registration
    ├── api/
    │   └── routes.py         # GET / and GET /health
    ├── core/
    │   ├── config.py         # Settings (env-based, no secrets in code)
    │   └── exceptions.py     # Structured JSON error handlers
    ├── schemas/
    │   └── common.py         # RootResponse, HealthResponse, ErrorResponse
    └── services/
        ├── health_service.py
        └── root_service.py
```

## Error format

All errors return a consistent shape, e.g. for HTTP 404:

```json
{
  "success": false,
  "error": {"code": "not_found", "message": "Not Found", "details": null}
}
```

Validation errors return HTTP 422 with field details under `error.details`;
unhandled errors return HTTP 500 without exposing internal details.
