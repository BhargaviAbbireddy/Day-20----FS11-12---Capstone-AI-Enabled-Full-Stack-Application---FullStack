# Capstone Midpoint Technical Checkpoint (Day 19)

**Project:** SupportDesk AI — AI-Enabled Support Ticket & Knowledge Assistant  
**Module:** FS11-12 Capstone (Day 19 Checkpoint)  
**Owner:** Bhargavi Abbireddy  
**Date:** 2026-12-14  

---

## 1. Checkpoint Readiness Checklist

| Checkpoint Criterion | Status | Evidence |
|---|---|---|
| Spec signed off (`SPEC.md` + `architecture.svg`) | Passed | 6 user stories with Given/When/Then AC, business rules, measurable NFRs, and architecture diagram committed spec-first. |
| Core end-to-end flow demonstrable | Passed | JWT Auth + RBAC (`employee`/`agent`), Ticket CRUD + SLA overdue detection, AI Triage with PII masking & human override, TF-IDF KB Search, Comments, and Observability metrics. |
| Test plan & automated tests started | Passed | Unit tests, API integration tests (`httpx` `TestClient`), 20-case AI evaluation suite, and Playwright E2E smoke test suite. |
| Governance & security risks listed | Passed | `docs/SECURITY_REVIEW.md` + automated SAST check (`scripts/security_audit.py`), 0 Critical/High issues open. |

---

## 2. Top 3 Agreed Actions for Day 20 Hardening & Demo

1. **Action 1 — Persistent Vector Index & Live LLM Evaluation Report (Owner: Bhargavi):**  
   Upgrade KB search to cache TF-IDF/embedding vectors across restarts and publish an automated 20-ticket evaluation summary CSV/JSON artifact in CI when an approved LLM API key is attached.
2. **Action 2 — Production Container Run & Dependency Audit in CI (Owner: Bhargavi):**  
   Verify `docker compose up --build` end-to-end on a clean Docker daemon host and enable automated `pip-audit` + `npm audit --audit-level=high` gating in `.github/workflows/ci.yml`.
3. **Action 3 — Accessibility & Rate-Limiting Polish (Owner: Bhargavi):**  
   Add per-IP/user rate limiting (`slowapi`) on `/api/auth/login` and `/api/ai/triage`, and run a full Lighthouse Accessibility audit targeting score >= 95 prior to final Day 20 Capstone Defense.
