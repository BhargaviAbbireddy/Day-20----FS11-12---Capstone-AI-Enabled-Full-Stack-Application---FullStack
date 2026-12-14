# AI Usage & Prompt Log — Day 19 & Day 20 Capstone

**Author:** Bhargavi Abbireddy  
**Track:** Full Stack (`FS11-12`)  
**Repository Governance:** [`AGENTS.md`](../AGENTS.md)  

---

## 1. Spec-First & Context Engineering Log

| Step | Task | Prompt / Context Used | AI Generated Output | Human Verification & Changes |
|---|---|---|---|---|
| 1 | Repo Rules & Spec | Provided Day 19 Capstone requirements + `AGENTS.md` constraints (parameterized SQL, RBAC `401/403`, PII masking, Pydantic validation) | Drafted `AGENTS.md`, `docs/SPEC.md` (6 user stories, Given/When/Then AC, 4 NFRs), and `docs/architecture.svg` | Reviewed SLA priority windows (`critical=4h, high=8h, medium=24h, low=72h`) and confirmed closed->open transition is blocked (`422`). |
| 2 | Backend API & Auth | Spec US-01 through US-06 + `sqlite3` persistence + OpenTelemetry telemetry | Generated FastAPI modules (`config.py`, `schemas.py`, `security.py`, `db.py`, `ticket_service.py`, `observability.py`, `main.py`) | Enforced least-privilege on `/api/auth/register` so self-registration cannot assign `agent` role; verified 32+ byte JWT test keys and RFC 7807 `422` handling. |
| 3 | AI Triage & RAG KB | Spec US-03/US-04 + OWASP LLM prompt-injection & PII masking rules | Built `ai_service.py` with regex PII redaction, `<ticket_input>` delimiters, OpenAI JSON mode, deterministic fallback, and TF-IDF KB search | Added explicit `INJECTION_PHRASES` stripping in fallback scoring and verified 20-case synthetic eval + out-of-scope `"not found"` guard. |
| 4 | Frontend SPA | React 19 + TypeScript + Vite + WCAG AA semantic labels | Built `LoginView`, `KpiStrip`, `CreateTicketModal`, `TicketDetailPanel`, `KbSearchPanel`, `ObservabilityPanel` | Fixed TypeScript interface field (`number` vs `int`), verified `<label htmlFor>` pairings, and added human override audit indicator (`ai_overridden`). |
| 5 | DevOps & Security | Dockerfiles, `docker-compose.yml`, GitHub Actions CI, `scripts/security_audit.py` | Created multi-stage container builds, CI workflow, and SAST scanner | Verified non-root Docker user, removed wildcard CORS, and confirmed `.env` is excluded in `.gitignore`. |
| 6 | Day 20 Action 1: Persistent Vector Cache & Eval CSV/JSON | Midpoint Checkpoint Action 1 + security constraint (avoid `pickle`) | Implemented two-tier memory + JSON disk TF-IDF index cache (`kb_index_cache.json`) and upgraded `scripts/eval_report.py` CSV/JSON export | Verified `max_diff == 0.0` against scikit-learn `TfidfVectorizer` math; added unit test proving disk reload across memory cache clear and auto-invalidation on newly resolved tickets. |
| 7 | Day 20 Action 3: Rate Limiting, Secret Guard & A11y | Midpoint Checkpoint Action 3 + `SECURITY_REVIEW.md` follow-ups + Lighthouse/axe audits | Wired `slowapi` rate limits (`429` Problem Details + `Retry-After`), `validate_runtime_security()` prod secret assertion, skip link, WCAG contrast, modal Escape focus, and table captions | Caught Playwright strict-mode locator collision and `axe-core` minor `aria-allowed-role` on `<form role="tabpanel">`; wrapped form in `<div role="tabpanel">` to achieve `100` Lighthouse Accessibility and `0` `axe-core` violations across all 5 views. |
| 8 | Day 20 Action 2: CI Gates & Dependency Audits | Midpoint Checkpoint Action 2 (`pip-audit`, `npm audit`, eval artifacts, Docker check) | Updated `.github/workflows/ci.yml` with `pip-audit`, `npm audit --audit-level=high`, `actions/upload-artifact@v4`, and `docker compose build` | Executed `pip-audit -r backend/requirements.txt` (`0` vulns), `npm audit --audit-level=high` (`0` vulns), and `docker compose config --quiet` (exit 0); documented local Docker Desktop daemon status honestly. |

---

## 2. Human vs. AI Contribution Summary
- **AI Assisted (~70% initial scaffolding & hardening helpers):** FastAPI route boilerplate, Pydantic schemas, React component markup/CSS, test skeletons, Dockerfile/CI templates, JSON TF-IDF serializer, and accessibility HTML/CSS polish.
- **Human Owned (~30% architecture, review, & verification):** Defined domain spec and SLA/RBAC rules in `SPEC.md` and `AGENTS.md`, enforced least-privilege registration, required zero-pickle JSON index serialization, verified `slowapi` key strategy and production secret guard, resolved ARIA `tabpanel` + contrast audit items, ran all 16 pytest + E2E + Lighthouse/axe + dependency audits, and prepared final defense artifacts.
