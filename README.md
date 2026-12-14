# SupportDesk AI — Capstone Full-Stack Application (Day 19)

**Track:** Full Stack (`FS11-12 Capstone`)  
**Author:** Bhargavi Abbireddy (`nbhargaviabbireddy@gmail.com`)  
**Repository:** https://github.com/BhargaviAbbireddy/Day-19----FS11-12---Capstone-AI-Enabled-Full-Stack-Application---FullStack  
**Spec:** [`docs/SPEC.md`](docs/SPEC.md) | **Architecture:** [`docs/architecture.svg`](docs/architecture.svg)  

---

## Overview

SupportDesk AI is a spec-driven, AI-enabled IT & Facilities support ticketing and knowledge assistant. It reduces manual triage time (6 min/ticket -> < 1 min) and misrouting (18% -> 0% on synthetic evaluation) while preserving strict human-in-the-loop control, PII protection, and role-based access control (RBAC).

---

## Key Capabilities

- **Auth & RBAC:** `bcrypt` password hashing, `HS256` JWT bearer auth, least-privilege employee signup, and IDOR isolation (`401` unauthenticated, `403` unauthorized).
- **Ticket Lifecycle & SLA Engine:** Persistent SQLite storage with parameterized queries, automatic priority SLA deadlines (`critical=4h`, `high=8h`, `medium=24h`, `low=72h`), overdue alerting, validated status transitions (`422` RFC 7807 Problem Details on invalid jumps), pagination, filtering, and comments.
- **AI Triage with PII Masking & Fallback:** Redacts emails, phones, and IDs before AI invocation (`[EMAIL_REDACTED]`, `[PHONE_REDACTED]`), wraps untrusted text in `<ticket_input>` injection delimiters, validates output against `AITriageResult` Pydantic schema, falls back deterministically when offline or rate-limited, and lets humans accept or override (`ai_overridden`).
- **Grounded KB Search (RAG):** TF-IDF cosine retrieval over runbooks and resolved tickets returning top-3 cited hits with match scores, or an explicit `"No matching knowledge base article found"` fallback for out-of-scope queries.
- **Observability & DevOps:** OpenTelemetry spans, structured JSON request logs (`X-Request-ID`, `latency_ms`), `/health`, agent-only `/api/metrics` (p50/p95 latency, tokens, USD cost, fallback rate), multi-stage Dockerfiles, `docker-compose.yml`, and GitHub Actions CI.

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
npm install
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

### Synthetic Demo Personas (Training Data Only)
- **Employee:** `ananya@demo.local` / `DemoPass#2026`
- **Support Agent:** `vikram@demo.local` / `DemoPass#2026`

---

## Verification & Test Commands

```bash
# 1. Backend unit, integration & 20-case AI evaluation tests
cd backend && python -m pytest tests -v

# 2. AI evaluation accuracy & latency benchmark
python scripts/eval_report.py

# 3. Static SAST & secret hygiene audit
python scripts/security_audit.py

# 4. Playwright E2E + screenshot capture
python e2e/test_e2e.py
```

---

## AI-vs-Human Contribution & Known Limitations

- **AI-Assisted (~70% scaffolding):** Initial FastAPI route structure, Pydantic schemas, React UI layout/CSS, Dockerfile/CI templates, and baseline test cases.
- **Human-Owned (~30% architecture, governance & validation):** Spec-first requirements (`SPEC.md`), repository rules (`AGENTS.md`), least-privilege registration fix, static parameterized SQL refactor eliminating SAST findings, PII regex & prompt-injection guard verification, E2E debugging, and security/checkpoint review.
- **Known Limitations (Tracked in [`docs/MIDPOINT_CHECKPOINT.md`](docs/MIDPOINT_CHECKPOINT.md)):**
  - Local TF-IDF KB search is rebuilt in memory per request (Day 20 action: persistent vector cache).
  - Live OpenAI API calls require an approved `OPENAI_API_KEY`; without one, the deterministic rule-engine fallback runs automatically.
  - Rate limiting (`slowapi`) and full Docker daemon smoke run are queued for Day 20 hardening.
