# Day 20 Final Capstone Review, Defense Q&A, Knowledge Exam & IDP

**Project:** SupportDesk AI — AI-Enabled Support Ticket Triage & Knowledge Assistant  
**Module:** FS11-12 Capstone (Day 20 Completion & Hardening)  
**Owner:** Bhargavi Abbireddy  
**Date:** 2026-12-14  

---

## 1. Midpoint Checkpoint Actions Closure (Day 19 -> Day 20)

| Checkpoint Action | Implemented Changes | Verification Evidence | Status |
|---|---|---|---|
| **Action 1 — Persistent Vector Index & CI Eval Artifacts** | Added SHA-256 signature-keyed memory + JSON disk TF-IDF cache (`kb_index_cache.json`) in `backend/app/ai_service.py` (no `pickle`); upgraded `scripts/eval_report.py` to output `reports/ai_eval_summary.csv` & `reports/ai_eval_summary.json` and wired `actions/upload-artifact@v4` in `.github/workflows/ci.yml`. | `test_kb_persistent_cache_reload_and_invalidation` PASSED; cold `69.94 ms` -> disk reload `26.94 ms` (and `9.08 ms` memory hit), exact cosine score `0.365`; 20/20 (100%) AI eval exported to CSV/JSON. | **Closed** |
| **Action 2 — Container Validation & CI Dependency Audits** | Added `pip-audit -r backend/requirements.txt`, `npm audit --audit-level=high`, and `docker compose build` gates to `.github/workflows/ci.yml`; updated `docker-compose.yml` env defaults for clean staging runs; added `validate_runtime_security()` production `JWT_SECRET_KEY` guard. | `pip-audit -r backend/requirements.txt`: 0 vulnerabilities; `npm audit --audit-level=high`: 0 vulnerabilities (70 packages); `docker compose config --quiet`: exit 0 (`Docker Compose v5.8.1`); note: host Docker Desktop daemon was offline during local run (`docker compose up --build` documented for running daemon/CI). | **Closed (CI & Config Verified; Daemon Smoke Documented)** |
| **Action 3 — Rate Limiting & Lighthouse >= 95 Accessibility** | Integrated `slowapi` rate limiting on `POST /api/auth/login` (`15/minute` per IP) & `POST /api/ai/triage` (`30/minute` per user/IP) returning RFC 7807 `429` + `Retry-After`; added skip link, WCAG AA contrast (`#1d4ed8`, `#b91c1c`, `#526071` placeholders), WAI-ARIA `tablist`/`tabpanel` fix, modal `Escape`/focus, and `<caption class="sr-only">`. | `test_rate_limiting_login_and_ai_triage_returns_429` PASSED; Google Lighthouse: **Accessibility 100, Best Practices 100, SEO 100**; `axe-core`: **0 violations across all 5 views** (`login_view`, `employee_ticket_queue`, `create_ticket_modal`, `kb_assistant_view`, `agent_observability_view`). | **Closed** |

---

## 2. Capstone Demo & Technical Q&A Defense Notes (10 min Demo + 10 min Q&A)

1. **Design Choice — Why JSON-based TF-IDF cache + Deterministic AI Fallback instead of `pickle` / LLM-only?**
   - Storing TF-IDF vocabulary, IDF weights, and CSR matrix coordinates in pure JSON (`kb_index_cache.json`) avoids Python `pickle` deserialization vulnerabilities (OWASP A08) while eliminating per-request corpus refitting across restarts.
   - Pairing `AITriageResult` Pydantic enum validation with a deterministic rule-engine fallback ensures the application never crashes on missing API keys, network timeouts, or `429` rate limits (`fallback_used: true` logged in `ai_telemetry`).
2. **Testing — Which automated test catches missing authorization or rate-limit enforcement?**
   - `test_rbac_idor_and_ticket_lifecycle` (`backend/tests/test_integration_api.py`) verifies unauthenticated requests return `401`, cross-employee ticket reads/comments return `403`, employee status transitions & `/api/metrics` return `403`, and invalid `closed -> open` transitions return `422` Problem Details.
   - `test_rate_limiting_login_and_ai_triage_returns_429` verifies `slowapi` rejects burst login/triage traffic with `429 Rate Limit Exceeded` and `Retry-After`.
3. **Security & Governance Control — How are PII, Prompt Injection, and Secrets controlled?**
   - `mask_pii()` redacts emails, phones, and SSN/card numbers before prompt construction (`[EMAIL_REDACTED]`, `[PHONE_REDACTED]`, `[ID_REDACTED]`).
   - User draft text is enclosed in `<ticket_input>...</ticket_input>` tags, injection phrases are stripped in deterministic scoring, and human operators retain final accept/override authority (`ai_overridden`).
   - Static SQL `?` bindings are enforced across all DB queries (`0` SAST findings), and `validate_runtime_security()` blocks default or short `JWT_SECRET_KEY` values when `APP_ENV=production`.

---

## 3. Final Specialization Knowledge Exam — Core Applied Review (Day 20)

- **Q1: Users report the AI feature is slow. Name three places to look.**
  - **Answer:** (1) LLM latency, timeouts, and token usage in OpenTelemetry spans / `/api/metrics` (`ai_p95_ms`, `input_tokens`/`output_tokens`), (2) external network round-trip / provider `429` retry delays, and (3) database queries or vector index rebuilds (mitigated here by `kb_index_cache.json`); consider response streaming or caching where appropriate.
- **Q2: An AI-generated endpoint lacks authorization checks. Which test would catch it?**
  - **Answer:** A negative RBAC / IDOR integration test where an unauthenticated client receives `401` and an authenticated lower-privilege user or non-owner (`employee` requesting another user's `/api/tickets/{id}` or `/api/metrics`) receives `403 Forbidden`.
- **Q3: How do you keep AI-assisted changes reviewable?**
  - **Answer:** Work spec-first (`SPEC.md` + `AGENTS.md`), use plan mode before edits, scope prompts to specific files, keep commits/PRs small with diff inspection, run automated unit/integration/E2E/SAST checks, and document AI vs human changes in `AI_USAGE_LOG.md`.
- **Q4: When is a prototype ready for a client demo but not production?**
  - **Answer:** When happy-path features work end-to-end for synthetic demo flows, but production hardening is incomplete (e.g., running with single-instance SQLite/in-memory rate limits rather than managed Postgres/Redis, local deterministic fallback instead of live SLA-backed LLM keys, or awaiting live container/production secrets deployment).

---

## 4. Final Competency Evidence Matrix (Self-Assessment & Evidence Pointers)

> *Note: Reviewer/Manager scores are left for live LMS review sign-off; learner self-assessment cites direct project artifacts.*

### Role-Specific Competencies (Full Stack Track; `*` = Critical >= 3 Required)
| Competency | Self-Rating (0–5) | Capstone Evidence | Reviewer Rating |
|---|---|---|---|
| AI-assisted full-stack implementation (Cursor/OpenCode) `*` | 4 | Spec-first FastAPI + React/TS build (`SPEC.md`, `AGENTS.md`, `AI_USAGE_LOG.md`, 4 scoped Git commits + Day 20 hardening) | Pending Reviewer |
| Backend API & database design `*` | 4 | Versioned SQLite migrations, RFC 7807 errors, SLA engine, pagination, static `?` SQL (`db.py`, `ticket_service.py`) | Pending Reviewer |
| Frontend engineering | 4 | React 19 + TS SPA with Lighthouse `100` Accessibility/Best Practices/SEO & `0` `axe-core` violations across 5 screens | Pending Reviewer |
| Secure coding & authentication `*` | 4 | `bcrypt`, `HS256` JWT, RBAC/IDOR (`401/403`), PII masking, prompt-injection delimiters, `slowapi` `429`, `0` SAST/audit vulns | Pending Reviewer |
| Automated testing (unit, integration, E2E) `*` | 4 | `16/16` pytest (unit, integration, 20-case AI eval, rate limit, cache) + Playwright E2E + `axe-core` | Pending Reviewer |
| LLM/agent integration | 4 | Structured JSON OpenAI SDK integration + deterministic fallback + persistent JSON TF-IDF RAG search + eval CSV/JSON | Pending Reviewer |
| CI/CD, deployment & observability | 4 | OpenTelemetry spans, JSON request logs, `/api/metrics`, multi-stage Dockerfiles, Compose YAML, gated GitHub Actions CI | Pending Reviewer |
| Debugging & root-cause analysis | 4 | Diagnosed Playwright strict-mode locator clash, `axe-core` `tabpanel` role violation, and `/favicon.ico` Lighthouse 404 | Pending Reviewer |

---

## 5. Individual Development Plan (30-Day Post-Program Plan)
- **Strengths:** (1) Spec-first engineering with strict RBAC/security hygiene (`0` SAST & dependency findings); (2) Full-stack verification discipline combining pytest, Playwright E2E, Lighthouse `100`, and `axe-core`.
- **Improvement Gaps:** (1) Execute full `docker compose up --build` smoke test on a host with an active Docker Desktop / Linux container daemon and Redis-backed distributed `slowapi` rate-limit storage; (2) Benchmark live external LLM accuracy/cost/latency (`OPENAI_API_KEY` or Azure OpenAI) against the 20-case synthetic suite in CI.
- **30-Day Live Project Stretch Assignment:** Ship one production-hardened AI feature (triage or RAG assistant) in a team repository backed by PostgreSQL + Alembic, Redis rate limiting, OpenTelemetry exporter, and CI/CD gated by `pytest`, Playwright, `pip-audit`, and `npm audit`.
