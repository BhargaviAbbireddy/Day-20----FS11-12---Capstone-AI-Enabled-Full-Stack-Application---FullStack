# AGENTS.md - Capstone Project Rules

## Stack & Structure
- `backend/`: Python 3.12+, FastAPI, Pydantic v2, SQLite (`sqlite3`), PyJWT, bcrypt, pytest, httpx, OpenTelemetry.
- `frontend/`: React 19, TypeScript, Vite, CSS Modules / clean semantic CSS.
- `docs/`: `SPEC.md`, `SECURITY_REVIEW.md`, `AI_USAGE_LOG.md`, `MIDPOINT_CHECKPOINT.md`, `architecture.svg`.
- `e2e/`: Playwright end-to-end tests and screenshot capture script.

## Commands
- Backend dev: `uvicorn app.main:app --reload --port 8000` (from `backend/`)
- Backend tests: `python -m pytest backend/tests -v`
- Frontend dev: `npm.cmd run dev` (from `frontend/`)
- Frontend build: `npm.cmd run build` (from `frontend/`)
- E2E tests: `python e2e/test_e2e.py`

## Coding & Security Rules
- Always use parameterized SQL queries (`?` placeholders); never format SQL strings.
- Never hardcode real secrets or API keys; read config via `os.getenv` / `.env`.
- Enforce RBAC (`401` unauthenticated, `403` unauthorized) on every protected route.
- Validate all LLM outputs with Pydantic schemas and provide deterministic fallbacks.
- Mask PII (emails, phones) before sending ticket text to external LLM APIs.
- Preserve accessibility: semantic landmarks, `<label>` on inputs, keyboard focus states.
- Definition of Done: code runs cleanly, unit/integration/E2E tests pass, security check has zero critical/high findings.
