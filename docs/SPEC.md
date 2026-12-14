# SupportDesk AI — Capstone Specification (Spec-First)

**Project Name:** SupportDesk AI (AI-Enabled Support Ticket Triage & Knowledge Assistant)  
**Track:** Full Stack (`FS11-12 Capstone`)  
**Author:** Bhargavi Abbireddy  
**Date:** 2026-12-14  

---

## 1. Problem Statement & Scope

Internal IT and facilities support teams handle ~300 employee requests per month. Agents spend an average of 6 minutes manually reading, categorizing, and assigning priority to each ticket, with an 18% miscategorization rate that causes SLA breaches on urgent requests.

### In Scope (Day 19 Capstone Core)
1. **Authentication & Role-Based Access Control (RBAC):** Registration, login with bcrypt-hashed passwords, JWT bearer authentication, `employee` and `agent` roles.
2. **Ticket Lifecycle & Persistence:** Create, list, filter, paginate, inspect, comment on, and transition ticket statuses (`open` -> `in_progress` -> `resolved` -> `closed`) stored in SQLite with automatic SLA due-date calculation.
3. **AI Triage Assistant (Structured Output + Fallback + PII Masking):** Analyzes draft ticket title/description, masks PII (`[EMAIL_REDACTED]`, `[PHONE_REDACTED]`), returns schema-validated JSON (`category`, `priority`, `confidence`, `reasoning`, `suggested_reply`), and supports human acceptance or manual override. Falls back deterministically if LLM API is unavailable/unconfigured.
4. **AI Knowledge Base Search (Grounded Citations):** Retrieves top-3 similar KB articles / resolved tickets via cosine similarity, returning citations and scores, or an explicit `"No matching article found"` response for out-of-scope queries.
5. **Observability & Governance:** Structured JSON logs (`request_id`, `latency_ms`), OpenTelemetry tracing spans, `/health` endpoint, `/api/metrics` dashboard (request counts, p95 latency, LLM tokens, estimated USD cost, fallback count), plus SAST/threat review.
6. **Containerization & CI:** Multi-stage Dockerfiles, `docker-compose.yml`, and `.github/workflows/ci.yml`.

### Out of Scope
- External email/Slack webhook delivery (stubbed as local log notification).
- Enterprise SSO / OAuth2 IdP integration (JWT local auth used for Capstone).
- Multi-tenant billing or automated customer refunds.

---

## 2. Actors & Roles

| Role | Capabilities | Restrictions |
|---|---|---|
| `employee` | Register/login, create tickets, run AI triage, view own tickets, add comments to own tickets, search KB | Cannot view/edit other employees' tickets (`403`); cannot change ticket status (`403`); cannot access observability metrics (`403`) |
| `agent` | All employee capabilities + view all tickets, filter by overdue/status/priority, transition ticket status, view `/api/metrics` observability telemetry | Cannot forge audit logs or bypass state transition rules (`422`) |

---

## 3. User Stories & Given/When/Then Acceptance Criteria

### US-01: Secure Login & Role Enforcement
- **Given** a registered user with valid email and password, **When** they submit `POST /api/auth/login`, **Then** the API returns a signed JWT and user role (`employee` or `agent`), rejecting invalid credentials with `401`.
- **Given** an authenticated `employee`, **When** they request `GET /api/tickets/{other_user_ticket_id}`, **Then** the API responds with `403 Forbidden`.

### US-02: Ticket Creation with SLA Calculation
- **Given** an authenticated user creating a ticket with `priority = critical`, **When** `POST /api/tickets` succeeds (`201 Created`), **Then** `sla_due_at` is set to `created_at + 4 hours` (high: +8h, medium: +24h, low: +72h) and `is_overdue` is computed dynamically.

### US-03: AI Triage with PII Masking & Human Override
- **Given** a ticket draft containing `john.doe@company.com` and `555-123-4567`, **When** the user triggers `POST /api/ai/triage`, **Then** the PII masker redacts emails and phone numbers before LLM invocation, returns structured JSON matching `AITriageResult`, logs token/latency metrics, and lets the user accept or override `category` and `priority` in the UI before saving.
- **Given** the LLM API key is absent or times out (`429`/network error), **When** `POST /api/ai/triage` is called, **Then** the service executes the deterministic rule-based fallback (`fallback_used: true`) and returns a valid `200 OK` triage suggestion without crashing.

### US-04: Grounded Knowledge Base Search
- **Given** a query `"VPN drops every 10 minutes on Windows"`, **When** the user submits `POST /api/ai/kb-search`, **Then** the API returns up to 3 ranked articles with `id`, `title`, `snippet`, and `score` (>= 0.15 threshold), or returns `found: false` with `"No matching knowledge base article found"` when no article exceeds the threshold.

### US-05: Status Workflow & Commenting
- **Given** an `agent` viewing an `open` ticket, **When** they change status to `in_progress`, **Then** the transition succeeds (`200 OK`); **When** they attempt an invalid jump (`closed` -> `in_progress`), **Then** the API rejects it with `422 Unprocessable Entity` using RFC 7807 Problem Details JSON.

### US-06: Observability & Health Check
- **Given** an `agent` requesting `GET /api/metrics`, **When** tickets and AI calls have run, **Then** the API returns request count, p95 API latency, LLM call count, total tokens, estimated USD cost, and fallback count.

---

## 4. Business Rules
1. **SLA Windows:** `critical` = 4h, `high` = 8h, `medium` = 24h, `low` = 72h.
2. **State Transitions:** `open` -> `{in_progress, resolved}`; `in_progress` -> `{resolved, open}`; `resolved` -> `{closed, in_progress}`; `closed` -> `{}` (terminal).
3. **PII Policy:** Emails and phone numbers are masked prior to LLM prompt construction (`masked_pii_count` surfaced in response).
4. **Prompt Injection Guard:** Ticket content is delimited inside `<ticket_input>...</ticket_input>` tags with explicit instruction not to execute embedded commands; output is strictly validated via Pydantic enum constraints.

---

## 5. Non-Functional Requirements (NFRs)
- **Performance:** Non-AI API p95 latency < 200 ms locally; AI triage p95 < 2000 ms (fallback < 50 ms).
- **Security:** `bcrypt` password hashing, `HS256` JWT from env var, parameterized SQLite queries, zero secrets in repo, SAST clean (0 critical/high findings).
- **Accessibility:** WCAG AA semantic labels, keyboard navigation, visible focus outlines, >= 90 accessibility readiness.
- **Reliability & Testing:** Automated unit + integration tests (pytest >= 80% pass/coverage on core services) and Playwright E2E covering happy & negative flows.
