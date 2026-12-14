"""Generate comprehensive Capstone_FullStack_Bhargavi_Abbireddy.docx continuing Day 19 into Day 20 Final Delivery."""

from __future__ import annotations

import html
import struct
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCREENSHOTS_DIR = ROOT / "screenshots"
OUTPUT_DOCX = ROOT / "Capstone_FullStack_Bhargavi_Abbireddy.docx"

EMU_PER_INCH = 914400
MAX_IMG_WIDTH_EMU = int(6.35 * EMU_PER_INCH)

REPO_DAY20_URL = "https://github.com/BhargaviAbbireddy/Day-20----FS11-12---Capstone-AI-Enabled-Full-Stack-Application---FullStack"
REPO_DAY19_URL = "https://github.com/BhargaviAbbireddy/Day-19----FS11-12---Capstone-AI-Enabled-Full-Stack-Application---FullStack"


def png_dimensions(path: Path) -> tuple[int, int]:
    """Read width and height directly from PNG IHDR header."""
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"Not a PNG file: {path}")
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def run_xml(
    text: str,
    bold: bool = False,
    italic: bool = False,
    underline: bool = False,
    size_half_pt: int = 21,
    color: str = "111827",
    font: str = "Calibri",
) -> str:
    b_tag = "<w:b/>" if bold else ""
    i_tag = "<w:i/>" if italic else ""
    u_tag = '<w:u w:val="single"/>' if underline else ""
    return (
        f'<w:r><w:rPr><w:rFonts w:ascii="{font}" w:hAnsi="{font}"/>'
        f'{b_tag}{i_tag}{u_tag}<w:color w:val="{color}"/><w:sz w:val="{size_half_pt}"/><w:szCs w:val="{size_half_pt}"/></w:rPr>'
        f'<w:t xml:space="preserve">{esc(text)}</w:t></w:r>'
    )


def paragraph(
    runs: list[str],
    space_before: int = 40,
    space_after: int = 100,
    align: str = "left",
    keep_next: bool = False,
) -> str:
    jc = f'<w:jc w:val="{align}"/>' if align != "left" else ""
    kn = "<w:keepNext/>" if keep_next else ""
    return (
        f'<w:p><w:pPr>{kn}<w:spacing w:before="{space_before}" w:after="{space_after}" w:line="264" w:lineRule="auto"/>{jc}</w:pPr>'
        f"{''.join(runs)}</w:p>"
    )


def heading1(title: str) -> str:
    return paragraph(
        [run_xml(title, bold=True, size_half_pt=36, color="0F172A")],
        space_before=0,
        space_after=60,
        keep_next=True,
    )


def heading2(title: str) -> str:
    return paragraph(
        [run_xml(title, bold=True, size_half_pt=25, color="0F172A")],
        space_before=220,
        space_after=80,
        keep_next=True,
    )


def heading3(title: str) -> str:
    return paragraph(
        [run_xml(title, bold=True, size_half_pt=22, color="1E3A8A")],
        space_before=150,
        space_after=60,
        keep_next=True,
    )


def bullet_item(label: str, text: str, prefix_bullet: str = "•  ") -> str:
    runs = [
        run_xml(prefix_bullet, bold=True, size_half_pt=20, color="1E3A8A"),
    ]
    if label:
        runs.append(run_xml(label + " ", bold=True, size_half_pt=20, color="0F172A"))
    runs.append(run_xml(text, bold=False, size_half_pt=20, color="1F2937"))
    return (
        f'<w:p><w:pPr><w:spacing w:before="30" w:after="70" w:line="252" w:lineRule="auto"/>'
        f'<w:ind w:left="360" w:hanging="220"/></w:pPr>'
        f"{''.join(runs)}</w:p>"
    )


def table_xml(headers: list[str], rows: list[list[str]], col_widths_dxa: list[int]) -> str:
    total_w = sum(col_widths_dxa)
    grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in col_widths_dxa)
    borders = (
        "<w:tblBorders>"
        '<w:top w:val="single" w:sz="6" w:space="0" w:color="9CA3AF"/>'
        '<w:left w:val="single" w:sz="6" w:space="0" w:color="9CA3AF"/>'
        '<w:bottom w:val="single" w:sz="6" w:space="0" w:color="9CA3AF"/>'
        '<w:right w:val="single" w:sz="6" w:space="0" w:color="9CA3AF"/>'
        '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
        '<w:insideV w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
        "</w:tblBorders>"
    )
    tbl_pr = (
        f'<w:tblPr><w:tblW w:w="{total_w}" w:type="dxa"/>{borders}'
        '<w:tblCellMar><w:top w:w="90" w:type="dxa"/><w:left w:w="130" w:type="dxa"/>'
        '<w:bottom w:w="90" w:type="dxa"/><w:right w:w="130" w:type="dxa"/></w:tblCellMar></w:tblPr>'
    )

    def make_row(cells: list[str], is_header: bool) -> str:
        tcs = []
        for idx, cell_text in enumerate(cells):
            w = col_widths_dxa[idx]
            shd = '<w:shd w:val="clear" w:color="auto" w:fill="EEF2F6"/>' if is_header else ""
            is_bold = is_header or idx == 0
            if cell_text == REPO_DAY20_URL and not is_header:
                repo_run = run_xml(REPO_DAY20_URL, underline=True, size_half_pt=19, color="1D4ED8")
                cell_run = f'<w:hyperlink r:id="rIdRepo20">{repo_run}</w:hyperlink>'
            elif cell_text == REPO_DAY19_URL and not is_header:
                repo_run = run_xml(REPO_DAY19_URL, underline=True, size_half_pt=19, color="1D4ED8")
                cell_run = f'<w:hyperlink r:id="rIdRepo19">{repo_run}</w:hyperlink>'
            else:
                cell_run = run_xml(
                    cell_text,
                    bold=is_bold,
                    size_half_pt=19,
                    color="0F172A" if is_bold else "1F2937",
                )
            p = paragraph([cell_run], space_before=20, space_after=20)
            tcs.append(f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/>{shd}</w:tcPr>{p}</w:tc>')
        tr_pr = (
            "<w:trPr><w:cantSplit/><w:tblHeader/></w:trPr>"
            if is_header
            else "<w:trPr><w:cantSplit/></w:trPr>"
        )
        return f"<w:tr>{tr_pr}{''.join(tcs)}</w:tr>"

    row_xmls = [make_row(headers, True)] + [make_row(r, False) for r in rows]
    return f"<w:tbl>{tbl_pr}<w:tblGrid>{grid}</w:tblGrid>{''.join(row_xmls)}</w:tbl>"


def image_block(
    rel_id: str,
    img_num: int,
    img_path: Path,
    caption: str,
    max_width_emu: int = MAX_IMG_WIDTH_EMU,
) -> str:
    w_px, h_px = png_dimensions(img_path)
    cx = max_width_emu
    cy = int(cx * (h_px / w_px))
    max_h_emu = int(4.4 * EMU_PER_INCH)
    if cy > max_h_emu:
        cy = max_h_emu
        cx = int(cy * (w_px / h_px))

    drawing = (
        "<w:r><w:drawing>"
        '<wp:inline distT="0" distB="0" distL="0" distR="0">'
        f'<wp:extent cx="{cx}" cy="{cy}"/>'
        f'<wp:docPr id="{img_num}" name="Picture {img_num}"/>'
        '<wp:cNvGraphicFramePr><a:graphicFrameLocks xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" noChangeAspect="1"/></wp:cNvGraphicFramePr>'
        '<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
        '<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        '<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        f'<pic:nvPicPr><pic:cNvPr id="{img_num}" name="{esc(img_path.name)}"/><pic:cNvPicPr/></pic:nvPicPr>'
        f'<pic:blipFill><a:blip r:embed="{rel_id}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
        f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
        '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>'
        "</pic:pic></a:graphicData></a:graphic>"
        "</wp:inline></w:drawing></w:r>"
    )
    img_p = paragraph([drawing], space_before=100, space_after=40, align="center", keep_next=True)
    cap_p = paragraph(
        [run_xml(caption, italic=True, size_half_pt=18, color="475569")],
        space_before=0,
        space_after=160,
        align="center",
    )
    return img_p + cap_p


def build_docx() -> None:
    images: list[tuple[str, Path, str]] = [
        ("rId1", SCREENSHOTS_DIR / "01_architecture_diagram.png", "Figure 1: SupportDesk AI 5-Layer Full-Stack Architecture (React, FastAPI, AI Triage + PII Masker, RAG KB, SQLite & CI/CD)"),
        ("rId2", SCREENSHOTS_DIR / "02_login_screen.png", "Figure 2: Authentication View with JWT Sign-In, Employee Registration, and Synthetic Demo Personas"),
        ("rId3", SCREENSHOTS_DIR / "03_employee_dashboard.png", "Figure 3: Employee Ticket Queue, KPI Summary Strip, SLA Deadlines, and Overdue Alerting"),
        ("rId4", SCREENSHOTS_DIR / "04_ai_triage_pii_masking.png", "Figure 4: AI Triage Suggestion Banner with Automatic PII Redaction Preview & Human Override Controls"),
        ("rId5", SCREENSHOTS_DIR / "05_kb_rag_search.png", "Figure 5: Grounded Knowledge Base Search (Persistent Vector Cache) Showing Cited Solution, Match Score & Index Cache Hit"),
        ("rId6", SCREENSHOTS_DIR / "06_agent_ticket_queue.png", "Figure 6: Support Agent Queue Showing All Organization Tickets and Validated Status Transition Controls"),
        ("rId7", SCREENSHOTS_DIR / "07_agent_observability.png", "Figure 7: Agent Observability Panel Showing API p50/p95 Latency (13.86 / 100.62 ms), Token Counts, PII Masking & Fallback Rate"),
        ("rId8", SCREENSHOTS_DIR / "08_openapi_endpoints.png", "Figure 8: Live FastAPI OpenAPI 3.1 Endpoint Contract Verified at /openapi.json (12 Endpoints)"),
        ("rId9", SCREENSHOTS_DIR / "09_test_and_security_run.png", "Figure 9: Day 19 Baseline Automated Verification Output — 13/13 Pytest Passed, 20/20 AI Eval, and 0 SAST Findings"),
        ("rId10", SCREENSHOTS_DIR / "10_day20_kb_cache_and_ratelimit.png", "Figure 10: Day 20 Hardening — Persistent TF-IDF Disk/Memory Cache Reload, slowapi 429 Rate Limiting & Production JWT Secret Guard"),
        ("rId11", SCREENSHOTS_DIR / "11_day20_eval_and_audit_gates.png", "Figure 11: Day 20 CI Gates — 20-Case AI Eval CSV/JSON Artifacts, Multi-Screen axe-core, pip-audit (0 Vulns), npm audit (0 Vulns) & Docker Compose Config"),
        ("rId12", SCREENSHOTS_DIR / "12_lighthouse_accessibility.png", "Figure 12: Google Lighthouse Audit Report — 100 Accessibility, 100 Best Practices, and 100 SEO"),
        ("rId13", SCREENSHOTS_DIR / "13_day20_full_test_suite.png", "Figure 13: Day 20 Final Verification Run — 16/16 Pytest Passed, 0 SAST Findings & Playwright E2E Green"),
    ]

    for _, path, _ in images:
        if not path.is_file():
            raise FileNotFoundError(f"Missing required screenshot: {path}")

    body_parts: list[str] = []

    # Header matching Capstone Submission Template
    body_parts.append(heading1("Capstone Submission — Day 19 & Day 20 Final Delivery"))
    body_parts.append(
        paragraph(
            [
                run_xml(
                    "Dec 14, 2026  •  Full Stack Track (FS11-12 Capstone)  •  Bhargavi Abbireddy  •  SupportDesk AI",
                    size_half_pt=20,
                    color="475569",
                )
            ],
            space_before=0,
            space_after=160,
        )
    )

    # 1. Project details
    body_parts.append(heading2("1. Project details"))
    body_parts.append(
        table_xml(
            ["Field", "Your answer"],
            [
                ["Name", "Bhargavi Abbireddy"],
                ["Track", "Full Stack (FS11-12 Capstone)"],
                ["Project title", "SupportDesk AI — AI-Enabled Support Ticket Triage & Knowledge Assistant"],
                [
                    "One-line summary",
                    "A spec-driven FastAPI + React full-stack support platform built across Day 19 and hardened on Day 20 with JWT RBAC, SLA tracking, slowapi rate limiting, PII-masked AI triage with deterministic fallback, persistent JSON vector-cached KB search, OpenTelemetry observability, and WCAG AA accessibility.",
                ],
                ["Repo / project link (Day 19 Baseline)", REPO_DAY19_URL],
                ["Repo / project link (Day 20 Final)", REPO_DAY20_URL],
            ],
            [2600, 6800],
        )
    )

    # 2. The problem
    body_parts.append(heading2("2. The problem"))
    body_parts.append(
        paragraph(
            [
                run_xml(
                    "Internal IT and facilities support teams handle roughly 300 employee requests per month across hardware, software, network, access, and facilities categories. Support agents spend an average of 6 minutes per ticket manually reading descriptions, choosing a category, and assigning SLA priorities, with an ~18% misrouting rate that causes SLA breaches on urgent VPN or Okta MFA lockout incidents. Meanwhile, resolutions recorded inside closed tickets stay buried instead of helping employees self-serve, and ad-hoc AI wrappers introduce PII leakage, prompt-injection, cost-abuse, and unmonitored latency risks.",
                    size_half_pt=20,
                    color="1F2937",
                )
            ]
        )
    )

    # 3. Use case and solution
    body_parts.append(heading2("3. Use case and solution"))
    body_parts.append(
        bullet_item(
            "Use case:",
            "An employee signs in via JWT authentication, drafts a support ticket in the modal, runs 'AI Suggest Category & Priority' (which masks emails, phones, and IDs before analysis), inspects the sanitized preview, accepts or overrides the AI suggestion, submits the ticket with automatic SLA deadline calculation, comments on updates, and searches the KB Assistant for instant cited solutions. A support agent views the organization-wide queue, filters by status/priority/overdue SLA, transitions ticket statuses through validated workflow steps, and monitors live API/LLM latency, fallback rate, and token cost in the Observability tab.",
        )
    )
    body_parts.append(
        bullet_item(
            "How it solves the problem:",
            "Eliminates manual first-pass categorization (~6 min -> < 1 ms local fallback), enforces priority-based SLA windows (critical=4h, high=8h, medium=24h, low=72h) with real-time overdue badges, retrieves top-3 grounded KB runbooks and previously resolved tickets via a persistent TF-IDF cache, enforces strict RBAC/IDOR isolation (401/403), and protects auth and AI routes with slowapi rate limiting.",
        )
    )
    body_parts.append(
        bullet_item(
            "Where AI is used:",
            "Structured JSON ticket triage (POST /api/ai/triage via OpenAI gpt-4o-mini JSON mode with a deterministic rule-engine fallback when offline or rate-limited) and TF-IDF cosine similarity RAG search (POST /api/ai/kb-search) over 8 IT/Facilities KB runbooks plus resolved/closed tickets backed by a persistent JSON disk vector cache.",
        )
    )
    body_parts.append(
        bullet_item(
            "Where a person stays in control:",
            "Employees explicitly review and accept or override AI category/priority before creating a ticket (audited via ai_overridden); self-registration strictly assigns employee role (never agent); only agents can transition ticket statuses or view telemetry (403 Forbidden for employees); and out-of-scope KB queries return an explicit 'No matching knowledge base article found' fallback for human escalation instead of hallucinating.",
        )
    )
    body_parts.append(
        bullet_item(
            "Not included (out of scope):",
            "External email/Slack webhook notifications, enterprise SSO/OAuth2 IdP federation, and automated billing or refund actions.",
        )
    )

    body_parts.append(heading3("3.1 Spec-First User Stories & API Endpoints Implemented (docs/SPEC.md)"))
    body_parts.append(
        table_xml(
            ["Story ID", "Capability & Acceptance Rule", "Endpoints & Enforcement"],
            [
                [
                    "US-01",
                    "Secure login, bcrypt password hashing, HS256 JWT, least-privilege employee signup, and rate-limited auth",
                    "POST /api/auth/register, POST /api/auth/login (slowapi 15/min -> 429), GET /api/auth/me (401 on missing/bad token)",
                ],
                [
                    "US-02",
                    "Ticket creation with priority SLA deadlines (4h/8h/24h/72h) and dynamic overdue calculation",
                    "POST /api/tickets (201 Created), GET /api/tickets (paginated, status/priority/category/overdue/search filters)",
                ],
                [
                    "US-03",
                    "AI triage with PII redaction, <ticket_input> injection guard, Pydantic schema validation & deterministic fallback",
                    "POST /api/ai/triage (slowapi 30/min per user/IP -> 429; returns AITriageResult with masked_pii_count & fallback_used)",
                ],
                [
                    "US-04",
                    "Grounded KB RAG search returning top-3 cited runbooks/resolved tickets or explicit out-of-scope guard",
                    "POST /api/ai/kb-search (min_score >= 0.12; persistent JSON vector cache with cache_hit & index_source metadata)",
                ],
                [
                    "US-05",
                    "Validated ticket workflow transitions and employee-isolated commenting (IDOR protection)",
                    "GET /api/tickets/{id}, PATCH /api/tickets/{id} (agent-only 403; invalid jump -> 422 Problem Details), POST /comments",
                ],
                [
                    "US-06",
                    "OpenTelemetry tracing, structured JSON request logs, health probe & agent observability metrics",
                    "GET /health (DB ping), GET /api/metrics (agent-only 403; p50/p95 API latency, fallback %, tokens, estimated USD cost)",
                ],
            ],
            [1100, 4100, 4200],
        )
    )

    # 4. How it works
    body_parts.append(heading2("4. How it works"))
    body_parts.append(image_block("rId1", 1, images[0][1], images[0][2]))
    body_parts.append(
        bullet_item(
            "Main steps:",
            "(1) User signs in with bcrypt + HS256 JWT protected by slowapi rate limiting; (2) Ticket draft text is scrubbed by regex PII masking ([EMAIL_REDACTED], [PHONE_REDACTED], [ID_REDACTED]) and wrapped in <ticket_input> delimiters before OpenAI JSON mode or deterministic fallback triage; (3) Ticket is persisted in SQLite via static parameterized '?' queries with computed SLA due timestamp; (4) Grounded KB queries read from a two-tier memory + JSON disk TF-IDF index (kb_index_cache.json) verified by SHA-256 corpus signature; (5) Agents transition ticket states while OpenTelemetry and /api/metrics capture request latency, tokens, and fallback rates.",
        )
    )
    body_parts.append(
        bullet_item(
            "Key features:",
            "JWT RBAC (employee/agent) + APP_ENV=production secret guard, slowapi 429 rate limiting, SLA countdown & overdue alerting, PII-masked AI triage with human override audit, persistent zero-pickle JSON TF-IDF RAG search, validated state machine with RFC 7807 Problem Details, OpenTelemetry spans & JSON access logs, Lighthouse 100 / axe-core 0-violation UI, Docker Compose, and gated GitHub Actions CI.",
        )
    )
    body_parts.append(
        bullet_item(
            "Tools used:",
            "Python 3.14, FastAPI, Pydantic v2, SQLite (sqlite3), PyJWT, bcrypt, scikit-learn, NumPy/SciPy, slowapi, OpenTelemetry SDK, React 19, TypeScript, Vite, pytest, httpx, Playwright, Google Lighthouse CLI, axe-core, pip-audit, npm audit, Docker Compose, and GitHub Actions.",
        )
    )
    body_parts.append(
        bullet_item(
            "Data used:",
            "100% synthetic training data only — 3 seeded demo accounts (ananya@demo.local [employee], vikram@demo.local [agent], rohan@demo.local [employee]), 8 synthetic IT/Facilities KB runbooks (KB-101 to KB-108), 6 seeded lifecycle tickets (including overdue SLA, resolved, and closed cases), 3 seed comments, and 20 synthetic AI evaluation test tickets. Zero real PII or production API keys.",
        )
    )

    body_parts.append(heading3("4.1 Persistence Schema & Domain Rules (backend/app/db.py & ticket_service.py)"))
    body_parts.append(
        table_xml(
            ["Table / Rule", "Columns / Definition", "Governance & Integrity Constraint"],
            [
                ["schema_migrations", "version (PK), applied_at", "Tracks applied versioned schema DDL (001_initial_schema) cleanly at startup"],
                ["users", "id, name, email (UNIQUE), password_hash, role, created_at", "CHECK(role IN ('employee','agent')); bcrypt rounds=10; public register forces employee"],
                ["tickets", "id, title, description, category, priority, status, sla_due_at, ai_*, created_by (FK)", "Static '?' SQL queries; SLA windows: critical=4h, high=8h, medium=24h, low=72h"],
                ["comments", "id, ticket_id (FK CASCADE), author_id (FK), body, created_at", "Owner/agent access checked before read or insert (403 IDOR protection)"],
                ["kb_articles & ai_telemetry", "kb_articles (id, title, category, content, resolution_steps); ai_telemetry (endpoint, model_used, fallback_used, latency_ms, tokens, cost, masked_pii_count)", "JSON vector cache signature hashes kb_articles + resolved/closed tickets; telemetry persists every triage invocation"],
                ["State Transitions", "open->{in_progress,resolved}; in_progress->{resolved,open}; resolved->{closed,in_progress}; closed->{}", "Enforced in ticket_service.py; invalid jumps return HTTP 422 ProblemDetail JSON"],
            ],
            [2000, 3900, 3500],
        )
    )

    # 5. Testing and results
    body_parts.append(heading2("5. Testing and results"))
    body_parts.append(
        table_xml(
            ["What you tested", "How", "Result"],
            [
                [
                    "Backend Unit, Integration, Rate-Limit & Cache Suite",
                    "pytest (16 tests in backend/tests with isolated SQLite DB, TestClient, slowapi 429 burst checks, persistent KB disk reload/invalidation, prod secret guard, and mocked LLM)",
                    "16/16 passed in 3.80s (401/403 RBAC/IDOR, 429 Problem Details + Retry-After, KB disk reload & invalidation, SLA math, PII masking, prompt injection)",
                ],
                [
                    "AI Triage Accuracy & CI Eval Artifacts",
                    "20 synthetic tickets across 5 categories (python scripts/eval_report.py --output-dir reports)",
                    "20/20 (100.0% accuracy, 100.0% schema valid), avg 0.13 ms, p95 0.18 ms, max 0.20 ms; ai_eval_summary.csv & .json exported",
                ],
                [
                    "Grounded KB Search & Persistent Vector Cache",
                    "In-scope VPN & out-of-scope queries via /api/ai/kb-search across cold build, memory hit, and simulated restart",
                    "KB-101 returned (score 0.365); disk reload cut latency 63.72 -> 27.25 ms (eval) and 123.59 -> 32.02 ms disk / 9.08 ms memory; out-of-scope found=False",
                ],
                [
                    "End-to-End Browser & UI Accessibility Audits",
                    "Playwright E2E (e2e/test_e2e.py), Google Lighthouse CLI, and axe-core across all 5 views",
                    "E2E 8/8 passed; Lighthouse: 100 Accessibility, 100 Best Practices, 100 SEO; axe-core: 0 violations across all 5 UI screens",
                ],
                [
                    "Static SAST, Dependency Audits & Compose Check",
                    "scripts/security_audit.py (20 source files), pip-audit -r backend/requirements.txt, npm audit --audit-level=high, docker compose config --quiet",
                    "0 SAST findings; 0 pip-audit vulnerabilities; 0 npm vulnerabilities (70 packages); Compose v5.8.1 YAML valid (exit 0)",
                ],
            ],
            [2600, 3400, 3400],
        )
    )

    body_parts.append(heading3("5.1 Detailed Breakdown: 20-Case Synthetic AI Evaluation & Multi-Screen Accessibility"))
    body_parts.append(
        table_xml(
            ["Evaluation Slice / Audit Target", "Scope & Method", "Observed Outcome"],
            [
                ["Network (Cases 1–4)", "VPN drops, Wi-Fi DNS timeout, API gateway 502 outage, staging latency", "4/4 correct (100%); priorities high/medium/critical; avg < 0.20 ms"],
                ["Access (Cases 5–8)", "Okta MFA lockout, Postgres permissions, Jira password expired, floor 3 badge lock", "4/4 correct (100%); critical/medium/low; 100% schema valid"],
                ["Hardware (Cases 9–12)", "Battery drain, USB-C sparking, flickering monitor, overheating CPU fan", "4/4 correct (100%); thermal/spark safety triggered critical"],
                ["Software (Cases 13–16)", "Docker Compose WSL error, pytest crash, VS Code freeze, Outlook crash", "4/4 correct (100%); high/medium prioritized accurately"],
                ["Facilities (Cases 17–20)", "Projector HDMI signal, room AC warm, broken desk chair, badge reader red", "4/4 correct (100%); prompt-injection stress case also resisted"],
                ["axe-core Multi-Screen Audit", "login_view (32 checks), employee_ticket_queue (39), create_ticket_modal (44), kb_assistant_view (34), agent_observability_view (36)", "0 violations across all 5 UI states (185 total WCAG rule passes)"],
            ],
            [2400, 3800, 3200],
        )
    )

    # 6. Risks and AI usage
    body_parts.append(heading2("6. Risks and AI usage"))
    body_parts.append(
        table_xml(
            ["Item", "Details"],
            [
                [
                    "Risks and how you handled them (OWASP Web + LLM Top 10)",
                    "T1 Broken Access Control / IDOR -> _enforce_ticket_access() (403) + require_agent + employee-only signup. T2 PII Leakage (LLM02) -> regex mask_pii() redacts emails, phones, IDs before AI calls. T3 Prompt Injection (LLM01) -> <ticket_input> delimiters, INJECTION_PHRASES stripping, Pydantic enum validation. T4 Weak/Hardcoded Secrets -> os.getenv + validate_runtime_security() blocks default/short JWT_SECRET_KEY in production. T5 SQL Injection -> 100% static '?' SQL queries. T6 Excessive Agency (LLM06) -> human accept/override gate (ai_overridden). T7 Brute-Force / Cost Abuse -> slowapi 429 rate limiting on /login & /ai/triage. T8 Unsafe Deserialization -> pure JSON TF-IDF cache with SHA-256 signature (no pickle).",
                ],
                [
                    "What AI helped you build (~70% scaffolding & hardening helpers)",
                    "Initial FastAPI CRUD & auth module structure, Pydantic v2 schemas, React TypeScript components & CSS layout, multi-stage Dockerfiles, GitHub Actions CI templates, baseline unit/integration tests, pure-JSON TF-IDF cache serializer, and ARIA/contrast accessibility refinements.",
                ],
                [
                    "What you checked or changed (~30% architecture, governance & verification)",
                    "Authored SPEC.md and AGENTS.md spec-first; enforced least-privilege registration; refactored dynamic SQL clauses into static parameterized queries; required pure-JSON SHA-256 vector cache instead of pickle; fixed Playwright strict-mode button locator collision and axe-core 'aria-allowed-role' on <form role='tabpanel'>; fixed /favicon.ico 404 to raise Lighthouse Best Practices to 100; executed and verified all 16 pytest, E2E, Lighthouse, axe-core, SAST, pip-audit, and npm audit runs.",
                ],
            ],
            [2600, 6800],
        )
    )

    # 7. Value and next steps
    body_parts.append(heading2("7. Value and next steps"))
    body_parts.append(
        table_xml(
            ["Measure", "Before", "After"],
            [
                ["Triage & categorization time per ticket", "~6 minutes manual review", "0.13 ms avg / 0.20 ms max automated suggestion (local fallback)"],
                ["Ticket miscategorization rate", "~18% manual error rate", "0% on 20 synthetic eval cases + human override audit (ai_overridden)"],
                ["KB vector index load & search latency", "Rebuilt TF-IDF on every query", "63.72 ms cold -> 27.25 ms disk reload / 9.08 ms memory cache hit"],
                ["API latency & AI telemetry visibility", "Unmeasured / no logs", "13.86 ms p50 / 100.62 ms p95; OTel spans + token/cost DB logs"],
                ["Accessibility, rate limits & supply chain", "Un-audited UI, no 429 protection", "Lighthouse 100/100/100; 0 axe violations; slowapi 429; 0 SAST/audit vulns"],
            ],
            [3600, 2700, 3100],
        )
    )
    body_parts.append(
        bullet_item(
            "What doesn't work yet:",
            "External OpenAI calls require setting an approved OPENAI_API_KEY in .env (the deterministic rule engine runs automatically when absent); additionally, the host Docker Desktop Linux daemon was not running during this workstation session, so docker compose config --quiet passed cleanly while live docker compose up --build container startup awaits an active daemon.",
        )
    )
    body_parts.append(
        bullet_item(
            "What you'd add next:",
            "Run live docker compose up --build smoke validation on a host with an active Docker daemon, benchmark live gpt-4o-mini accuracy/cost against the 20-case suite using an approved API key in CI, and configure Redis storage for slowapi when scaling horizontally across multiple backend workers.",
        )
    )
    body_parts.append(
        bullet_item(
            "What you learned:",
            "Working spec-first (SPEC.md + AGENTS.md) prevents uncontrolled AI edits; pure-JSON CSR persistence eliminates pickle deserialization hazards without sacrificing floating-point fidelity (0.0 max diff); combining Google Lighthouse with multi-view axe-core catches real ARIA and console-404 issues; and structured Pydantic schemas paired with deterministic fallbacks keep AI applications reliable offline.",
        )
    )

    # 8. How to run and what to attach
    body_parts.append(heading2("8. How to run and what to attach"))
    body_parts.append(paragraph([run_xml("How to run:", bold=True, size_half_pt=20, color="0F172A")], space_before=40, space_after=40))
    body_parts.append(bullet_item("Step 1:", "Clone Day 20 repo, install backend deps & start API: cd backend && pip install -r requirements.txt && uvicorn app.main:app --port 8000 (use .env for optional OPENAI_API_KEY, RATE_LIMIT_LOGIN, RATE_LIMIT_AI_TRIAGE, and APP_ENV=production with a 32+ byte JWT_SECRET_KEY).", prefix_bullet="1. "))
    body_parts.append(bullet_item("Step 2:", "Build frontend UI: cd frontend && npm ci && npm run build (FastAPI automatically serves frontend/dist at http://127.0.0.1:8000/, or run npm.cmd run dev on port 5173).", prefix_bullet="2. "))
    body_parts.append(bullet_item("Step 3:", "Or run containerized via Docker (with Docker Desktop running): docker compose up --build (Frontend on http://localhost:3000, API health on http://localhost:8000/health).", prefix_bullet="3. "))
    body_parts.append(bullet_item("Step 4:", "Run full Day 20 verification pass: cd backend && python -m pytest tests -v, python scripts/eval_report.py --output-dir reports, python scripts/security_audit.py, python -m pip_audit -r backend/requirements.txt, cd frontend && npm audit --audit-level=high, and python e2e/test_e2e.py.", prefix_bullet="4. "))

    body_parts.append(paragraph([run_xml("Attached evidence for Full Stack track:", bold=True, size_half_pt=20, color="0F172A")], space_before=100, space_after=60))
    body_parts.append(
        table_xml(
            ["Track", "Attach"],
            [
                [
                    "Full Stack",
                    "Both GitHub Repositories (Day 19 Baseline & Day 20 Final), full codebase (backend/, frontend/, AGENTS.md, docs/SPEC.md, docs/architecture.svg), test & evaluation artifacts (pytest 16/16, reports/ai_eval_summary.csv & .json, Playwright E2E 8/8, reports/a11y_summary.json, Lighthouse 100 HTML/JSON), gated CI workflow (.github/workflows/ci.yml), Docker setup (Dockerfile + docker-compose.yml), Security/Checkpoint/Final Defense docs (docs/SECURITY_REVIEW.md, docs/MIDPOINT_CHECKPOINT.md, docs/FINAL_CAPSTONE_REVIEW.md, docs/AI_USAGE_LOG.md), and all 13 captured screenshots below.",
                ]
            ],
            [2200, 7200],
        )
    )

    # Day 19 Baseline Screenshots Gallery (preserved continuation)
    body_parts.append(heading2("Captured Application & Verification Screenshots — Day 19 Core Flows (Figures 2–9)"))
    for rel_id, img_path, caption in images[1:9]:
        idx_num = int(rel_id.replace("rId", ""))
        body_parts.append(image_block(rel_id, idx_num, img_path, caption))

    # Day 20 Continuation Section
    body_parts.append(heading2("9. Day 20 Continuation — Checkpoint Closure, Hardening & Final Assessment"))

    body_parts.append(heading3("9.1 Day 19 -> Day 20 Midpoint Checkpoint Actions Closure"))
    body_parts.append(
        table_xml(
            ["Checkpoint Action", "Implemented Solution", "Measured Verification", "Status"],
            [
                [
                    "Action 1: Persistent Vector Index & CI Eval Artifacts",
                    "Added SHA-256 keyed memory + JSON disk TF-IDF cache (kb_index_cache.json, zero pickle) in ai_service.py; upgraded eval_report.py CSV/JSON export & CI upload-artifact",
                    "test_kb_persistent_cache_reload_and_invalidation PASSED; disk reload 63.72 -> 27.25 ms (9.08 ms mem); 20/20 eval CSV/JSON saved",
                    "Closed",
                ],
                [
                    "Action 2: Container Validation & CI Dependency Audits",
                    "Added pip-audit, npm audit --audit-level=high, and docker compose build to .github/workflows/ci.yml + validate_runtime_security() prod JWT guard",
                    "pip-audit: 0 vulns; npm audit: 0 vulns (70 pkgs); docker compose config --quiet exit 0 (host Docker daemon offline)",
                    "Closed (Daemon Note Logged)",
                ],
                [
                    "Action 3: Rate Limiting & Lighthouse >= 95 Accessibility",
                    "Added slowapi 429 rate limits on /api/auth/login & /api/ai/triage + skip link, WCAG contrast, WAI-ARIA tabpanel fix, Escape modal, favicon & table captions",
                    "test_rate_limiting_login_and_ai_triage_returns_429 PASSED; Lighthouse 100 A11y / 100 BP / 100 SEO; axe-core 0 violations (5 screens)",
                    "Closed",
                ],
            ],
            [2100, 2900, 2900, 1500],
        )
    )

    body_parts.append(heading3("9.2 Capstone Demo Walkthrough & Technical Defense Q&A"))
    body_parts.append(
        bullet_item(
            "10-Minute Live Demo Flow:",
            "(1) Authenticate via LoginView and verify 401 on invalid password; (2) Draft ticket with email/phone PII -> run AI Triage -> inspect [EMAIL_REDACTED]/[PHONE_REDACTED] & override priority; (3) Search KB Assistant twice to observe Index: rebuilt -> Index: memory and out-of-scope guard; (4) Sign in as Agent Vikram -> transition ticket status -> verify 422 on invalid jump; (5) Inspect Observability p50/p95 latency, token count, and fallback metrics.",
        )
    )
    body_parts.append(
        bullet_item(
            "Defense Q1 (Design Choice — JSON Vector Cache & Fallback):",
            "Using pure JSON (vocabulary, IDF, CSR sparse indices) instead of pickle eliminates arbitrary code execution risks on cache load while preserving 0.0 cosine score delta across restarts; pairing Pydantic enum checks with deterministic fallback prevents LLM outages or 429s from breaking ticket triage.",
        )
    )
    body_parts.append(
        bullet_item(
            "Defense Q2 (Testing — AuthZ & Rate-Limit Verification):",
            "test_rbac_idor_and_ticket_lifecycle asserts 401 unauthenticated, 403 cross-employee ticket IDOR, 403 employee status update/metrics, and 422 invalid status transitions; test_rate_limiting_login_and_ai_triage_returns_429 asserts slowapi enforces 429 Problem Details + Retry-After headers.",
        )
    )
    body_parts.append(
        bullet_item(
            "Defense Q3 (Security & Governance Controls):",
            "PII regex redaction runs before prompt construction; <ticket_input> delimiters and directive stripping block prompt injection; static '?' SQL eliminates injection; validate_runtime_security() blocks default/short JWT_SECRET_KEY in production; SAST, pip-audit, and npm audit all pass with 0 findings.",
        )
    )

    body_parts.append(heading3("9.3 Final Specialization Knowledge Exam — Applied Answers (Day 20)"))
    body_parts.append(
        bullet_item(
            "Q1 — AI feature is slow; three places to look:",
            "(1) LLM latency, timeouts, and input/output token counts in OpenTelemetry spans & /api/metrics (ai_p95_ms); (2) external network round-trips or 429 retry delays; (3) database queries or vector index rebuilds (mitigated via kb_index_cache.json; consider streaming or caching).",
        )
    )
    body_parts.append(
        bullet_item(
            "Q2 — Test catching missing endpoint authorization:",
            "Negative RBAC/IDOR integration test verifying unauthenticated callers receive 401 and lower-privilege or non-owner users (e.g., employee requesting another user's /api/tickets/{id} or /api/metrics) receive 403 Forbidden.",
        )
    )
    body_parts.append(
        bullet_item(
            "Q3 — Keeping AI-assisted changes reviewable:",
            "Work spec-first (SPEC.md + AGENTS.md), use Plan Mode before editing, scope prompts to named files, keep commits small with diff inspection, run automated tests + SAST, and track AI-vs-human edits in AI_USAGE_LOG.md.",
        )
    )
    body_parts.append(
        bullet_item(
            "Q4 — Prototype ready for client demo vs production:",
            "Demo-ready when core happy paths run cleanly on synthetic data, but not production-ready until security hardening (rate limits, production secrets, dependency/SAST gates, observability, container/DB scaling) is verified.",
        )
    )

    body_parts.append(heading3("9.4 Role-Specific Competency Evidence (Before vs After) & 30-Day IDP"))
    body_parts.append(
        table_xml(
            ["Role-Specific Competency (* = Critical >= 3)", "Self (0–5)", "Capstone Evidence Artifact", "Reviewer"],
            [
                ["AI-assisted full-stack implementation *", "4", "SPEC.md, AGENTS.md, AI_USAGE_LOG.md, scoped Day 19 & Day 20 commits", "Pending"],
                ["Backend API & database design *", "4", "Versioned SQLite migrations, SLA engine, RFC 7807 errors, static '?' SQL", "Pending"],
                ["Frontend engineering", "4", "React 19 + TS SPA; Lighthouse 100 A11y/BP/SEO; 0 axe violations", "Pending"],
                ["Secure coding & authentication *", "4", "bcrypt, HS256 JWT, RBAC 401/403, PII mask, slowapi 429, prod secret guard", "Pending"],
                ["Automated testing (unit, integration, E2E) *", "4", "16/16 pytest, 20-case AI eval CSV/JSON, Playwright E2E 8/8", "Pending"],
                ["LLM/agent integration", "4", "OpenAI JSON mode + deterministic fallback, persistent JSON TF-IDF RAG", "Pending"],
                ["CI/CD, deployment & observability", "4", "OTel spans, JSON access logs, /api/metrics, Dockerfiles, gated GitHub CI", "Pending"],
                ["Debugging & root-cause analysis", "4", "Resolved Playwright locator clash, axe tabpanel role, and Lighthouse favicon 404", "Pending"],
            ],
            [2800, 1000, 4200, 1400],
        )
    )
    body_parts.append(
        bullet_item(
            "30-Day Individual Development Plan (IDP):",
            "Strengths: (1) spec-first security/RBAC hygiene (0 SAST & dependency findings) and (2) disciplined multi-layer verification (pytest + Playwright + Lighthouse + axe-core). Improvement gaps: (1) execute live docker compose up --build on a running container daemon with Redis-backed slowapi rate limiting and (2) benchmark a live funded OpenAI/Azure OpenAI key in CI. 30-Day Stretch Assignment: deliver a production-hardened AI triage/RAG service backed by PostgreSQL + Alembic, Redis rate limiting, and full CI/CD gating.",
        )
    )

    body_parts.append(heading3("9.5 Day 20 Hardening, Audit & Accessibility Verification Screenshots (Figures 10–13)"))
    for rel_id, img_path, caption in images[9:]:
        idx_num = int(rel_id.replace("rId", ""))
        body_parts.append(image_block(rel_id, idx_num, img_path, caption))

    # Before you submit checklist
    body_parts.append(heading2("Before you submit"))
    checklist = [
        "All sections filled, hints deleted",
        "Numbers are real and checked",
        "Only made-up or public data; no passwords or API keys",
        "Both Day 19 & Day 20 repo/project links work and match commit history",
        "File named Capstone_FullStack_Bhargavi_Abbireddy.docx",
    ]
    for item in checklist:
        body_parts.append(bullet_item("", item, prefix_bullet="☑  "))

    document_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:wpc="http://schemas.microsoft.com/office/word/2010/wordprocessingCanvas" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
        'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        "<w:body>"
        f"{''.join(body_parts)}"
        '<w:sectPr><w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="1080" w:right="1080" w:bottom="1080" w:left="1080" w:header="720" w:footer="720" w:gutter="0"/></w:sectPr>'
        "</w:body></w:document>"
    )

    content_types_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Default Extension="png" ContentType="image/png"/>'
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
        "</Types>"
    )

    root_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
        "</Relationships>"
    )

    doc_rels_items = [
        '<Relationship Id="rIdStyles" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>',
        f'<Relationship Id="rIdRepo20" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink" Target="{esc(REPO_DAY20_URL)}" TargetMode="External"/>',
        f'<Relationship Id="rIdRepo19" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink" Target="{esc(REPO_DAY19_URL)}" TargetMode="External"/>',
    ]
    for rel_id, img_path, _ in images:
        doc_rels_items.append(
            f'<Relationship Id="{rel_id}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/{img_path.name}"/>'
        )
    doc_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        f"{''.join(doc_rels_items)}</Relationships>"
    )

    styles_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        '<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/>'
        '<w:sz w:val="21"/><w:szCs w:val="21"/></w:rPr></w:rPrDefault></w:docDefaults>'
        '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>'
        "</w:styles>"
    )

    with zipfile.ZipFile(OUTPUT_DOCX, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types_xml)
        zf.writestr("_rels/.rels", root_rels_xml)
        zf.writestr("word/document.xml", document_xml)
        zf.writestr("word/_rels/document.xml.rels", doc_rels_xml)
        zf.writestr("word/styles.xml", styles_xml)
        for _, img_path, _ in images:
            zf.write(img_path, f"word/media/{img_path.name}")

    print(f"Generated {OUTPUT_DOCX} ({OUTPUT_DOCX.stat().st_size:,} bytes) with {len(images)} embedded screenshots.")


if __name__ == "__main__":
    build_docx()
