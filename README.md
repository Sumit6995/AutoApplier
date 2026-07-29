# AI Job Application Agent

Production-oriented FastAPI + React system that searches jobs across portals, matches them to your resume with AI, generates tailored resumes/cover letters, and assists with applications — **always stopping for confirmation before the final submit**.

## Compliance

- Does **not** spam employers
- Does **not** bypass CAPTCHA
- Does **not** break portal Terms of Service
- Portal adapters prefer public/search URLs and compliant fallbacks over brittle scraping
- Apply assistant fills forms then **waits for explicit user confirmation**

## Stack

| Layer | Tech |
|-------|------|
| Backend | Python 3.12, FastAPI, SQLAlchemy, Alembic, PostgreSQL |
| AI | OpenAI GPT, LangGraph agent pipeline |
| Automation | Playwright (under `backend/automation/`) |
| Scheduler | APScheduler (15 / 30 / 60 min) |
| Auth | JWT (access + refresh) |
| Frontend | React, Vite, TailwindCSS, Recharts, Material Icons |
| Deploy | Docker Compose |

## Project layout

```
job-agent/
  backend/
    api/            # FastAPI routes + DI
    services/       # Business logic
    agents/         # LangGraph job agent
    automation/     # Playwright apply assistant
    database/       # Engine + sessions
    models/         # SQLAlchemy ORM
    schemas/        # Pydantic models
    repositories/   # Repository pattern
    utils/          # Config, JWT, encryption, logging
    alembic/        # Migrations
    tests/
  frontend/         # React dashboard
  docker/           # Dockerfiles + nginx
  docker-compose.yml
```

## Quick start (local Windows — no Docker)

This machine setup uses **SQLite** (no Postgres required) and a portable Node under `tools/node`.

```bat
cd job-agent
start-local.bat
```

Or manually:

```bat
:: Backend
cd job-agent\backend
.venv\Scripts\activate
set PYTHONPATH=%CD%
uvicorn main:app --host 127.0.0.1 --port 8000 --reload

:: Frontend (new terminal; portable Node on PATH)
set PATH=E:\AutoApplier\job-agent\tools\node;%PATH%
cd job-agent\frontend
npm run dev
```

- UI: http://127.0.0.1:5173  
- API docs: http://127.0.0.1:8000/docs  
- Health: http://127.0.0.1:8000/health  

Register a new account in the UI (use a normal email like `you@example.com`).

Optional: set `OPENAI_API_KEY` in `.env` for full AI matching / resume generation.

## Quick start (Docker)

```bash
cd job-agent
cp .env.example .env   # or use the provided .env and edit secrets
# Set OPENAI_API_KEY in .env for full AI features
docker compose up --build
```

- API: http://localhost:8000/docs  
- UI: http://localhost:5173  

## Local development

### Backend

```bash
cd job-agent/backend
python -m venv .venv
# Windows: .venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
# Ensure Postgres is running and DATABASE_URL is set
alembic upgrade head   # or rely on auto create_all in dev
uvicorn main:app --reload --port 8000
```

### Frontend

```bash
cd job-agent/frontend
npm install
npm run dev
```

## Core APIs

| Method | Path | Purpose |
|--------|------|---------|
| POST | `/login` | JWT login |
| POST | `/auth/register` | Create account |
| POST | `/resume/upload` | Upload resume |
| GET | `/jobs` | List stored jobs |
| POST | `/jobs/search` | Multi-portal search |
| POST | `/jobs/match` | AI match score |
| POST | `/resume/generate` | JD-tailored resume PDF |
| POST | `/cover-letter` | Cover letter |
| POST | `/apply` | Prepare apply / confirm submit |
| GET | `/dashboard` | Metrics |
| POST | `/agent/run` | LangGraph autonomous pipeline |
| GET | `/applications/export` | Excel export |

### Apply flow (human-in-the-loop)

1. `POST /apply` with `confirm_submit=false` → fills form, returns `requires_confirmation=true`
2. User reviews browser / notes (CAPTCHA completed manually if shown)
3. `POST /apply` with `confirm_submit=true` and `application_id` → final submit only

## LangGraph agent nodes

`search_jobs → read_job → analyse_jd → score_match → generate_resume → generate_cover_letter → open_browser → fill_form → wait_confirmation → submit → save_result`

## Testing

```bash
cd job-agent/backend
pytest -q
```

## Configuration

All secrets live in `.env` (see `.env.example`). Never commit real API keys or portal passwords. Portal credentials, if stored, are Fernet-encrypted via `ENCRYPTION_KEY`.

## Bonus features included

- Excel export of applications
- Resume version history
- AI interview question generator (`POST /interview-prep`)
- Skill gap analysis on match
- Automatic follow-up reminders (scheduler)
