# SkillNova AI — Smart Project Studio: Implementation Plan

> Status: **PLAN ONLY — awaiting approval.** No application code was changed
> to produce this plan. Implementation starts only after approval of this
> document (and the open decisions in §10).

## 1. What exists today (verified by inspection)

| Area | Current state | Files |
|---|---|---|
| Frontend | Single-page React+Vite (no router), anchor sections: Hero, Project Discovery, Tutorials, AI Assistant, Backend status | `frontend/src/App.jsx`, `components/*`, `services/api.js` (base `http://localhost:8002`), Vite port **5175** |
| Backend | FastAPI app factory, routers: `/`, `/health`, `/recommendations`, `/tutorials`, `/ai`, `/rag` | `backend/app/main.py` (port **8002**), `api/*.py` |
| Project search/recommendation | TF-IDF + skill-overlap + difficulty-fit recommender over a **20-project sample catalog** (ML/AI/Python/Java/Web/Android). No project ids, no details endpoint, no category/technology/type filters beyond difficulty | `app/ml/recommender.py`, `app/ml/sample_projects.py`, `POST /recommendations/projects` |
| Local AI | Ollama provider (`/api/chat`, `/api/tags`, stdlib HTTP, never auto-pulls); chat-only interface, en/mr/hi prompts; Gemini = inactive stub behind env | `app/ai/ollama_provider.py`, `app/ai/gemini_provider.py`, `app/ai/factory.py` |
| RAG | PDF/TXT upload → chunk → `nomic-embed-text` embeddings → FAISS → grounded `llama3.2` answers with sources | `app/rag/*`, `POST /rag/documents`, `POST /rag/ask` |
| Data layer | **No database.** Sample catalog in code; `datasets/` empty; RAG index is local files | — |
| Tests | `tests/test_rag.py` (8 unittest cases, offline fakes) | — |
| Verified live | `GET :8002/health` 200, frontend `:5175/` 200 (checked this session) | — |

Conclusion: search, local AI, embeddings/FAISS, and the section-based UI all
exist as reusable foundations. Smart Project Studio is an **additive module**,
not a rebuild.

## 2. Gap analysis (goal → today → needed)

| Goal | Gap |
|---|---|
| Natural-language search, filters, mr/hi | Recommender takes interests+skills, English TF-IDF only (Devanagari text tokenises poorly); no filters, no ids |
| Project details | None — only recommendation cards |
| AI specification | None; Ollama chat returns free text, no structured/validated output |
| Code generation | None; no templates, no file model, no quality checks |
| Code Studio (copy/ZIP) | None; frontend has no file viewer/copy/ZIP (no router, editor, highlighter, or zip libs) |
| Custom builder, error solver, learning mode, docs generator | None (later phases) |
| Quality checker | None; generated code must be statically checked and honestly labelled |
| PostgreSQL / saved projects | Deferred — sample catalog + stateless generation first |

## 3. Design principles (safety/quality, §10 of the brief)

1. **Nothing writes to a student's disk or project folder from the server.**
   Generation returns file contents in memory; the student explicitly copies
   files or downloads a ZIP to a folder they choose. Overwrite-without-confirmation
   is impossible by design in slice 1.
2. **Honest labelling:** catalog stays `dataset_status: "sample"`; every
   generated project carries `verification_status` — deterministic template
   files vs `ai-generated (not verified)`. Untested code is never called verified.
3. **No secrets:** generated projects use SQLite by default and a `.env.example`
   with placeholders; a secret-pattern scan runs in the quality checker.
   No destructive shell commands are generated; setup instructions are
   non-destructive and explained.
4. **Validate everything AI returns:** Pydantic schemas for specs; JSON-mode
   Ollama output with one repair retry; file paths sanitised (no `..`,
   absolute paths, or drive letters); size/file-count caps.
5. **Existing features keep working:** `/recommendations` is untouched; Studio
   is a new additive section. All Python (backend logic), frontend is presentation.
6. **Free/local only:** Ollama `llama3.2` + `nomic-embed-text` (already
   installed). Gemini stays an inactive stub.

## 4. Proposed module map (new code only)

```
backend/app/studio/                # mirrors app/rag/ structure
  __init__.py
  catalog.py       # extended catalog access (ids, details, filters)
  search.py        # semantic search: embeddings/FAISS + TF-IDF blend + filters
  specification.py # prompts + structured spec generation/validation
  templates.py     # deterministic, tested skeletons per stack (FastAPI+SQLite, React, CLI…)
  generation.py    # file-by-file generation (template files + LLM-filled files)
  quality.py       # static checks: structure, ast.parse, imports vs deps, secret scan
  zip_export.py    # stdlib zipfile, path-validated in-memory ZIP
  errors.py        # domain errors → HTTP mapping (as in app/rag)
  service.py       # orchestration (spec → files → quality report → zip readiness)
backend/app/schemas/studio.py    # ProjectSummary/Detail, Search*, Specification*,
                                   # GeneratedFile, GenerateFile*, ZipRequest, QualityReport
backend/app/api/studio.py        # router prefix /studio (thin handlers)
frontend/src/components/ProjectStudio.jsx   # search + filters + results + details + spec view
frontend/src/components/CodeStudio.jsx      # file explorer, viewer, copy, ZIP download
frontend/src/services/api.js     # + studio client functions (existing file, additive)
frontend/src/App.jsx, Navbar.jsx, App.css   # + one section, one nav link, appended styles
backend/app/ai/base.py + ollama_provider.py # + additive generate_json() (existing chat unchanged)
tests/test_studio.py             # offline unit/API tests with a fake AI provider
```

Catalog change (additive, recommender-safe): extend each `SAMPLE_PROJECTS`
entry with `project_id` (slug), `project_type`, `features`, `learning_outcomes`,
`stacks` (supported variants), `long_description`. The existing recommender
reads only its known columns, so `/recommendations` behaviour is unchanged.

## 5. First slice (for approval) — items 1–5 of the brief

### 5.1 Project Search — `POST /studio/search`
Request: `{query, language, category?, difficulty?, technology?, project_type?, skills?, limit}`
Response: ranked `ProjectSummary[]` (+ `dataset_status: "sample"`, score, match reasons).
Implementation: embed catalog once with `nomic-embed-text` → FAISS (reuse the
`app/rag` pattern), embed the query (multilingual-friendly), blend with the
existing TF-IDF/skill score, then apply hard filters. *(TF-IDF alone would
fail Marathi/Hindi queries; embeddings solve this with already-installed models.)*

### 5.2 Project Details — `GET /studio/projects/{project_id}`
Full detail: overview, features, difficulty, skills, technologies, stacks,
learning outcomes, suggested file outline. Frontend: detail panel in Project Studio.

### 5.3 AI Project Specification — `POST /studio/specification`
Input: `{project_id, stack?, customization_notes?, language}` (custom free-text
requirements → Phase 2).
Output (Pydantic-validated): title, summary, recommended stack, modules,
data entities, API endpoints, folder structure, dependencies, setup/run/test
instructions, assumptions. Sources labelled: catalog template vs
`llama3.2`-generated. Stateless: the client keeps the spec and passes it back
for generation (no DB needed yet).

### 5.4 Code Generation — `POST /studio/generate-file` (per file, called by the client in a loop)
Hybrid strategy (recommended, §10-Q1):
- **Templates** (deterministic, syntax-checked) for boilerplate: folder
  skeleton, `requirements.txt`/`package.json`, `.env.example`, DB config,
  README skeleton, run/test instructions.
- **LLM file-by-file** for project-specific logic (main app module, routes,
  models), each returned as `{path, language, content, explanation, source}`.
- Per-file calls give visible progress, per-file cancel (AbortController),
  and survive one slow/failed file. (One mega-request would take many
  minutes on CPU `llama3.2` — measured ~30 s for a short answer — and fail atomically.)

### 5.5 Quality check (slice level) — runs server-side per generated file & whole project
Static only in slice 1: required-file structure, `ast.parse` syntax check for
`.py`, import-vs-dependency consistency (AST imports vs declared deps),
path safety, secret scan, size caps. Report: `{ok, errors[], warnings[], verification_status}`.
**No generated code is executed in slice 1** (see §10-Q3).

### 5.6 Code Copy & ZIP — `POST /studio/download-zip`
Input: the generated `{files[]}`. Stdlib `zipfile` in memory → `application/zip`;
paths re-validated server-side. Frontend Code Studio: file explorer tree,
viewer (`<pre>`, no new editor dependency in slice 1), **copy file**, **copy all
code**, **download ZIP**, per-file explanation shown under the viewer.

### Acceptance criteria for slice 1
- Search works in English and at least one mr/hi query; filters narrow results.
- A sample project (e.g. Student Attendance System) yields a validated spec.
- Generating produces a coherent file set; Python files pass `ast.parse`;
  quality report is shown and labels AI files “not verified”.
- Copy buttons and ZIP download work; ZIP contains exactly the shown files.
- `/health`, `/recommendations`, `/ai/*`, `/rag/*` unchanged; `npm run build` passes;
  `tests/test_studio.py` passes offline; live Ollama smoke test for one spec.

## 6. Later phases (after slice 1 proves out)

| Phase | Brief § | Scope |
|---|---|---|
| 2 | §3 Custom Builder | Free-text requirements → spec (clarifying assumptions listed), tech recommendation, then same generation pipeline |
| 3 | §4 Advanced Code Studio | Regenerate/modify selected file or feature (`POST /studio/regenerate-file`), richer editor highlighting |
| 4 | §5 AI Error Solver | `{error, code, language}` → explanation + corrected snippet + how to apply. Pasted code is never executed |
| 5 | §6 Quality Checker++ | Optional, explicit opt-in sandboxed test run (temp dir, timeout, no network) for Python projects; default static-only |
| 6 | §7 Learning Mode + §8 Docs Generator | Overview/architecture/tech explanations, setup/customize guides, viva questions, future scope; full report (abstract → conclusion) as `docs/PROJECT_REPORT.md` inside the ZIP and as a UI view |
| 7 | §9 Data layer | PostgreSQL catalog + saved projects/user accounts (replacing the sample catalog behind the same schemas); Gemini provider activation behind backend env (existing stub) |

## 7. Testing strategy (per module, consistent with `tests/test_rag.py`)
Offline unit tests with a fake AI provider (spec validation, templates compile,
quality checker catches bad syntax/missing deps/traversal/secret patterns,
ZIP contents, search filters); API contract tests via TestClient; one live
Ollama smoke test; frontend `npm run build` + manual check on **5175/8002**.

## 8. Risks & honest limitations
- **LLM latency/quality on CPU:** file-by-file generation of a full project
  may take several minutes total; templates keep most files instant and reliable.
- **Generated code correctness:** static checks catch syntax/import issues,
  not logic bugs — hence labelling, explanations, and learning guidance.
- **Multilingual search:** embeddings help; exact mr/hi phrasing quality
  depends on `nomic-embed-text` and will be spot-checked live.
- **Sample catalog:** 20 projects, clearly labelled; real catalog arrives with Phase 7 DB.

## 9. Ports & compatibility
Frontend stays on **5175**, backend on **8002** (current config, unchanged).
MyChatGPT and other projects are not touched.

## 10. Open decisions (needed before implementation)
1. **Generation strategy:** hybrid template+LLM (recommended) vs LLM-only vs template-only?
2. **UI surface:** new “Project Studio” section alongside Project Discovery (recommended, non-breaking) vs replacing Project Discovery?
3. **Running generated tests:** static-only in slice 1 (recommended); sandboxed execution only as an explicit opt-in later phase — agree?
4. Approve slice 1 scope (§5) to implement?
