# SupportDesk AI — Capstone Full-Stack Application (Day 19 & Day 20 Final)

**Track:** Full Stack (`FS11-12 Capstone`)  
**Author:** Bhargavi Abbireddy (`nbhargaviabbireddy@gmail.com`)  
**Repository:** https://github.com/BhargaviAbbireddy/Day-20----FS11-12---Capstone-AI-Enabled-Full-Stack-Application---FullStack  
**Day 19 Baseline:** https://github.com/BhargaviAbbireddy/Day-19----FS11-12---Capstone-AI-Enabled-Full-Stack-Application---FullStack  
**Spec:** [`docs/SPEC.md`](docs/SPEC.md) | **Architecture:** [`docs/architecture.svg`](docs/architecture.svg) | **Final Review:** [`docs/FINAL_CAPSTONE_REVIEW.md`](docs/FINAL_CAPSTONE_REVIEW.md)

---

## Overview

SupportDesk AI is a spec-driven, AI-enabled IT & Facilities support ticketing and knowledge assistant. Built across Day 19 and hardened on Day 20, it cuts manual triage time (~6 min/ticket -> < 1 ms local fallback) and misrouting (~18% -> 0% on 20-case synthetic eval) while enforcing human-in-the-loop control, PII masking, JWT RBAC, rate limiting, and WCAG AA accessibility (`100` Lighthouse Accessibility).

---

## Key Capabilities

- **Auth, RBAC & Secret Guard:** `bcrypt` password hashing, `HS256` JWT bearer auth, least-privilege employee signup, IDOR isolation (`401` unauthenticated, `403` unauthorized), and startup assertion rejecting default/short `JWT_SECRET_KEY` values when `APP_ENV=production`.
- **Rate Limiting (`slowapi`):** Configurable per-IP limiting on `POST /api/auth/login` (`15/minute`) and per-user/IP limiting on `POST /api/ai/triage` (`30/minute`) returning RFC 7807 `429 Rate Limit Exceeded` JSON with `Retry-After` and `X-RateLimit-*` headers.
- **Ticket Lifecycle & SLA Engine:** Persistent SQLite storage with parameterized `?` queries, priority SLA deadlines (`critical=4h`, `high=8h`, `medium=24h`, `low=72h`), overdue alerting, validated status transitions (`422` RFC 7807 Problem Details), pagination, filtering, and comments.
- **AI Triage with PII Masking & Fallback:** Redacts emails, phones, and IDs before AI invocation (`[EMAIL_REDACTED]`, `[PHONE_REDACTED]`, `[ID_REDACTED]`), wraps untrusted text in `<ticket_input>` delimiters, validates against `AITriageResult` Pydantic schema, falls back deterministically when offline or rate-limited, and tracks human overrides (`ai_overridden`).
- **Persistent Vector-Cached KB Search (RAG):** TF-IDF cosine retrieval over 8 runbooks and resolved tickets using a two-tier memory + JSON disk vector cache (`kb_index_cache.json`, keyed by SHA-256 corpus signature, zero `pickle` deserialization) with automatic invalidation on newly resolved tickets and an explicit out-of-scope fallback.
- **Accessibility & Observability:** WCAG AA UI (`100` Lighthouse Accessibility, Best Practices & SEO; `0` `axe-core` violations across all 5 views), OpenTelemetry spans, structured JSON access logs (`X-Request-ID`, `latency_ms`), `/health`, `/api/metrics`, multi-stage Dockerfiles, `docker-compose.yml`, and gated GitHub Actions CI (`pytest`, AI eval CSV/JSON artifacts, SAST, `pip-audit`, `npm audit`).

---

## Quick Start (Local Development)

### 1. Backend (FastAPI + SQLite)
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend (React + TypeScript + Vite)
```bash
cd frontend
npm ci
npm run build
# Development mode with HMR:
npm run dev
```
> When `frontend/dist` is built, the FastAPI server also serves the UI directly at `http://127.0.0.1:8000/`.

### 3. Docker Compose
```bash
docker compose up --build
```
- Frontend: `http://localhost:3000`
- Backend API / Health: `http://localhost:8000/health`

### Environment Variables
Copy `.env.example` to `.env` if customizing settings:
- `APP_ENV` (`development` | `staging` | `production` — `production` enforces >= 32-byte non-default `JWT_SECRET_KEY`)
- `RATE_LIMIT_ENABLED` (`true`), `RATE_LIMIT_LOGIN` (`15/minute`), `RATE_LIMIT_AI_TRIAGE` (`30/minute`)
- `OPENAI_API_KEY` (leave blank for built-in deterministic fallback)

### Synthetic Demo Personas (Training Data Only)
- **Employee:** `ananya@demo.local` / `DemoPass#2026`
- **Support Agent:** `vikram@demo.local` / `DemoPass#2026`

---

## Verification & Test Commands

```bash
# 1. Backend unit, integration, rate-limit, cache & AI eval tests (16/16)
cd backend && python -m pytest tests -v

# 2. 20-case AI evaluation benchmark + CSV/JSON artifact export
python scripts/eval_report.py --output-dir reports

# 3. Static SAST & secret hygiene audit + dependency audits
python scripts/security_audit.py
python -m pip_audit -r backend/requirements.txt
cd frontend && npm audit --audit-level=high

# 4. Playwright E2E + UI screenshot capture
python e2e/test_e2e.py

# 5. Day 20 verification screenshots + submission DOCX generation
python scripts/capture_day20_screenshots.py
python scripts/generate_capstone_docx.py
```

---

## AI-vs-Human Contribution & Known Limitations

- **AI-Assisted (~70% initial scaffolding & hardening helpers):** FastAPI route boilerplate, Pydantic schemas, React component markup/CSS, test skeletons, Dockerfile/CI templates, JSON TF-IDF cache serializer, and accessibility markup updates.
- **Human-Owned (~30% architecture, governance & validation):** Spec-first requirements (`SPEC.md`), repository rules (`AGENTS.md`), least-privilege registration fix, static parameterized SQL refactor, zero-pickle JSON index design, `slowapi` rate-limit key strategy & production secret guard, Lighthouse + `axe-core` multi-screen verification, and final technical defense review.
- **Known Limitations:**
  - Live OpenAI API calls require configuring an approved `OPENAI_API_KEY`; without one, the deterministic rule-engine fallback runs automatically (`20/20` on synthetic eval).
  - `docker compose config --quiet` passed (`Docker Compose v5.8.1`), while running live `docker compose up --build` requires starting the Docker Desktop daemon on the host (the Docker daemon was stopped on the local Windows workstation during verification).
  - `slowapi` defaults to in-memory storage per process; multi-replica horizontal scaling in production would configure a shared Redis storage URI.
