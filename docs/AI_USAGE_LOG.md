# AI Usage & Prompt Log — Day 19 Capstone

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

---

## 2. Human vs. AI Contribution Summary
- **AI Assisted (~70% initial scaffolding):** FastAPI route boilerplate, Pydantic schemas, React component markup/CSS, test skeletons, and Dockerfile templates.
- **Human Owned (~30% architecture, review, & verification):** Defined domain spec and SLA/RBAC rules in `SPEC.md` and `AGENTS.md`, enforced least-privilege registration, tuned TF-IDF similarity threshold (`0.12`) to avoid false positives, ran all unit/integration/E2E tests, and conducted security/checkpoint review.
