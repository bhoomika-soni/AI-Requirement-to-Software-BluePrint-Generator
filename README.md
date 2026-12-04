# AppForge AI

AI Requirement-to-Software Blueprint Generator. Describe an application in plain English and get a structured blueprint: requirements, roles, screens, database schema, API endpoints, architecture advice, workflows and a validation report.

## Features
- Registration, login and logout with a JWT in an HTTP-only cookie
- Saved projects and blueprint history per user (SQLite)
- Search, view and delete saved blueprints
- Tabbed results with JSON and Markdown export, and PDF through the browser's print dialog
- Profile and password settings

## How generation works
1. **Intent extraction** - detects the domain, features and roles
2. **Design generation** - tables, APIs, screens, relationships, access rules, workflows
3. **Schema enrichment** - field types and example responses
4. **Validation** - consistency issues, warnings and a score
5. **Final assembly** - one blueprint with an ID and timestamp

By default generation is rule-based (domain templates) and needs no API key. An Anthropic model can optionally be used.

The validator also has an auto-repair mode (used by the evaluation script and some tests). The web app does not enable it, because it can add unwanted tables and routes.

## Technology
React, TypeScript, Vite, plain CSS / Python, FastAPI, Pydantic, Uvicorn / SQLite, SQLModel, SQLAlchemy / PyJWT, scrypt password hashing / Pytest

## Setup

Requirements: Python 3.10+, Node.js 18+. Run commands from the project root.

```powershell
python -m venv venv
venv\Scripts\activate          # macOS/Linux: source venv/bin/activate
pip install -r backend/requirements.txt
copy .env.example .env         # macOS/Linux: cp .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Paste the generated value into `.env` as `JWT_SECRET`.

```powershell
cd frontend
npm install
```

Leave `VITE_API_BASE_URL` empty if you create `frontend/.env`.

## Run

Backend (project root):
```powershell
uvicorn backend.main:app --reload
```

Frontend (second terminal):
```powershell
cd frontend
npm run dev
```

Open http://localhost:5173. API documentation: http://localhost:8000/docs.

## Test
```powershell
pytest
cd frontend
npm run typecheck
npm run build
```

## API

| Method | Path | Login |
|---|---|---|
| GET | /health | No |
| POST | /compile/full | Optional; results are saved when logged in |
| GET | /export/json/{spec_id}, /export/markdown/{spec_id} | Needed for saved blueprints |
| POST | /auth/register, /auth/login, /auth/logout | - |
| GET | /auth/me | Yes |
| PATCH | /auth/profile, /auth/change-password | Yes |
| POST, GET | /projects | Yes |
| GET, DELETE | /projects/{id} | Yes |
| GET | /blueprints | Yes |
| GET, DELETE | /blueprints/{id} | Yes |

Logged-in requests that change data need the `X-CSRF-Token` header with the token returned at login.

## Optional LLM mode
```powershell
pip install anthropic
```
Set `ANTHROPIC_API_KEY` and `LLM_PROVIDER=anthropic` in `.env`. If a call fails, templates are used instead; check the server log. Calls cost money and are slower.

## Structure
```text
backend/
  main.py          app, generation and export routes
  config.py        settings
  database.py      SQLite connection and sessions
  dependencies.py  login and CSRF checks
  models/          pipeline, database and API models
  pipeline/        the five stages
  routes/          auth, projects, blueprints
  services/        database logic
  security/        passwords, tokens, rate limits
  llm/             optional LLM adapter
  evaluation/      prompt evaluation script
frontend/src/      pages, components, context, hooks, services, router, styles
tests/             pytest suite
```

## Deployment notes
- Serve over HTTPS with `COOKIE_SECURE=true` and a strong `JWT_SECRET`.
- Serve the frontend and API from one origin, with unknown paths returning `index.html`.
- Rate limits and the anonymous cache are per process; run a single process.
- Behind a reverse proxy, use `--proxy-headers --forwarded-allow-ips=<proxy address>`.
- Back up `appforge.db`. Table changes are not migrated automatically.

## License
Intended as MIT. Add a `LICENSE` file before publishing.
