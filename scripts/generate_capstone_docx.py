"""Generate Capstone_FullStack_Bhargavi_Abbireddy.docx continuing Day 19 into Day 20 Final Delivery."""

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

REPO_URL = "https://github.com/BhargaviAbbireddy/Day-20----FS11-12---Capstone-AI-Enabled-Full-Stack-Application---FullStack"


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
        space_before=200,
        space_after=80,
        keep_next=True,
    )


def heading3(title: str) -> str:
    return paragraph(
        [run_xml(title, bold=True, size_half_pt=22, color="1E3A8A")],
        space_before=140,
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
            if cell_text == REPO_URL and not is_header:
                repo_run = run_xml(REPO_URL, underline=True, size_half_pt=19, color="1D4ED8")
                cell_run = f'<w:hyperlink r:id="rIdRepo">{repo_run}</w:hyperlink>'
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
            [run_xml("Dec 14, 2026  •  Full Stack Track (FS11-12)  •  Bhargavi Abbireddy", size_half_pt=20, color="475569")],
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
                    "A spec-driven FastAPI + React full-stack support platform with JWT RBAC, SLA tracking, slowapi rate limiting, PII-masked AI triage with deterministic fallback, persistent vector-cached KB RAG search, and OpenTelemetry observability.",
                ],
                ["Repo / project link", REPO_URL],
            ],
            [2400, 7000],
        )
    )

    # 2. The problem
    body_parts.append(heading2("2. The problem"))
    body_parts.append(
        paragraph(
            [
                run_xml(
                    "Internal IT and facilities support teams process roughly 300 employee requests per month. Support agents spend an average of 6 minutes per ticket manually reading, categorizing, and assigning SLA priorities, with an ~18% misrouting rate that causes SLA breaches on urgent VPN or MFA lockout incidents and leaves prior resolutions buried inside closed tickets.",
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
            "An employee signs in, drafts a support request, runs AI Suggest Category & Priority (which redacts PII before analysis), reviews or overrides the suggested classification, submits the ticket, and searches the KB Assistant. A support agent inspects all organization tickets, transitions statuses through validated states, posts comments, and monitors API/LLM latency and token telemetry.",
        )
    )
    body_parts.append(
        bullet_item(
            "How it solves the problem:",
            "Eliminates manual first-pass categorization, enforces priority-based SLA deadlines (4h critical, 8h high, 24h medium, 72h low) with overdue badges, retrieves top-3 grounded KB runbooks/resolved tickets via a persistent TF-IDF cache, protects auth/AI endpoints with slowapi rate limits, and isolates employee data via strict RBAC and ownership checks.",
        )
    )
    body_parts.append(
        bullet_item(
            "Where AI is used:",
            "Structured JSON ticket triage (POST /api/ai/triage using OpenAI SDK with deterministic rule-engine fallback) and TF-IDF cosine RAG knowledge search (POST /api/ai/kb-search) over 8 KB runbooks and resolved tickets with persistent JSON disk caching.",
        )
    )
    body_parts.append(
        bullet_item(
            "Where a person stays in control:",
            "Employees explicitly accept or override AI category/priority prior to ticket creation (tracked via ai_overridden); only agent accounts can transition ticket statuses (403 Forbidden for employees); and out-of-scope KB queries explicitly fall back to human escalation instead of hallucinating.",
        )
    )
    body_parts.append(
        bullet_item(
            "Not included (out of scope):",
            "External email/Slack webhook notifications, enterprise SSO/OAuth2 IdP integration, and automated refund or billing actions.",
        )
    )

    # 4. How it works
    body_parts.append(heading2("4. How it works"))
    body_parts.append(image_block("rId1", 1, images[0][1], images[0][2]))
    body_parts.append(
        bullet_item(
            "Main steps:",
            "(1) User authenticates with bcrypt + HS256 JWT under slowapi rate limits; (2) Draft text passes through regex PII masking and <ticket_input> prompt-injection delimiters before LLM or deterministic triage; (3) Ticket is saved in SQLite using static parameterized queries with computed SLA due date; (4) Persistent JSON TF-IDF index serves KB queries across restarts while OpenTelemetry and /api/metrics record latency, tokens, and cost.",
        )
    )
    body_parts.append(
        bullet_item(
            "Key features:",
            "JWT RBAC (employee/agent) + production secret guard, slowapi 429 rate limiting, SLA countdown & overdue alerting, PII-masked AI triage with override audit, persistent JSON TF-IDF RAG search, RFC 7807 errors, OpenTelemetry observability, Lighthouse 100 accessibility, Docker Compose, and gated GitHub Actions CI.",
        )
    )
    body_parts.append(
        bullet_item(
            "Tools used:",
            "Python 3.14, FastAPI, Pydantic v2, SQLite (sqlite3), PyJWT, bcrypt, scikit-learn, slowapi, OpenTelemetry, React 19, TypeScript, Vite, pytest, httpx, Playwright, Lighthouse, axe-core, pip-audit, Docker Compose, and GitHub Actions.",
        )
    )
    body_parts.append(
        bullet_item(
            "Data used:",
            "100% synthetic training data only — 3 demo users (ananya@demo.local, vikram@demo.local, rohan@demo.local), 8 synthetic IT/Facilities KB articles (KB-101 to KB-108), 6 seed tickets, and 20 synthetic AI evaluation test tickets. No real PII or production API keys.",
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
                    "pytest (16 tests with isolated SQLite DB, TestClient, slowapi 429 checks, persistent KB disk reload/invalidation, prod secret guard, and mocked LLM)",
                    "16/16 passed in 3.95s (401/403 RBAC/IDOR, 429 Problem Details, KB disk cache hit & invalidation, SLA math, PII masking, prompt injection)",
                ],
                [
                    "AI Triage Accuracy & CI Eval Artifacts",
                    "20 synthetic tickets across 5 categories (python scripts/eval_report.py --output-dir reports)",
                    "20/20 (100.0% accuracy, 100.0% schema valid), avg 0.13 ms, p95 0.15 ms, max 0.22 ms; CSV & JSON artifacts generated",
                ],
                [
                    "Grounded KB Search & Persistent Vector Cache",
                    "In-scope VPN & out-of-scope queries via /api/ai/kb-search across cold build, memory hit, and simulated restart",
                    "KB-101 returned (score 0.365); disk reload cut latency 69.94 -> 26.94 ms (eval) and 123.59 -> 32.02 ms disk / 9.08 ms memory; out-of-scope found=False",
                ],
                [
                    "End-to-End Browser & UI Accessibility Audits",
                    "Playwright E2E (e2e/test_e2e.py), Google Lighthouse CLI, and axe-core across all 5 views",
                    "E2E 8/8 passed; Lighthouse: 100 Accessibility, 100 Best Practices, 100 SEO; axe-core: 0 violations across all 5 UI screens",
                ],
                [
                    "Static SAST, Dependency Audits & Compose Check",
                    "scripts/security_audit.py, pip-audit -r backend/requirements.txt, npm audit --audit-level=high, docker compose config --quiet",
                    "0 SAST findings (20 files); 0 pip-audit vulnerabilities; 0 npm vulnerabilities (70 packages); Compose v5.8.1 YAML valid",
                ],
            ],
            [2600, 3400, 3400],
        )
    )

    # 6. Risks and AI usage
    body_parts.append(heading2("6. Risks and AI usage"))
    body_parts.append(
        table_xml(
            ["Item", "Details"],
            [
                [
                    "Risks and how you handled them",
                    "1) PII in prompts -> regex masker redacts emails, phones, and IDs before AI calls. 2) Prompt injection -> <ticket_input> delimiters, directive stripping, Pydantic enum validation. 3) Brute-force / AI cost abuse -> slowapi 429 rate limiting on /login and /ai/triage. 4) Weak prod secrets -> validate_runtime_security() blocks default/short JWT_SECRET_KEY in production. 5) Unsafe cache deserialization -> pure JSON TF-IDF cache with SHA-256 signature (no pickle). 6) IDOR / SQLi -> 403 owner checks + static ? SQL.",
                ],
                [
                    "What AI helped you build",
                    "Initial FastAPI CRUD & auth module structure, Pydantic schemas, React component & CSS layout, Dockerfile/CI templates, baseline tests, pure-JSON TF-IDF cache serialization, and ARIA/contrast accessibility refinements.",
                ],
                [
                    "What you checked or changed",
                    "Verified all code against SPEC.md and AGENTS.md; enforced least-privilege registration; refactored dynamic SQL into static parameterized queries; replaced pickle idea with SHA-256 verified JSON vector caching; diagnosed Playwright locator clash & axe-core tabpanel ARIA violation to reach 100 Lighthouse Accessibility & 0 axe violations; verified all 16 pytest + E2E + dependency audits.",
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
                ["Triage & categorization time per ticket", "~6 minutes manual review", "0.13 ms avg / 0.22 ms max automated suggestion (local fallback)"],
                ["Ticket miscategorization rate", "~18% manual error rate", "0% on 20 synthetic eval cases + human override audit"],
                ["KB vector index load & search latency", "Rebuilt TF-IDF on every query", "69.94 ms cold -> 26.94 ms disk reload / 9.08 ms memory cache hit"],
                ["API latency & accessibility readiness", "Unmeasured / un-audited UI", "13.86 ms p50 / 100.62 ms p95; Lighthouse 100 A11y & 0 axe violations"],
            ],
            [3800, 2600, 3000],
        )
    )
    body_parts.append(
        bullet_item(
            "What doesn't work yet:",
            "External OpenAI calls require setting OPENAI_API_KEY in .env (falls back deterministically without it); host Docker Desktop daemon was offline during local verification so live docker compose up --build container execution awaits an active daemon (Compose YAML v5.8.1 validated clean and CI runs docker compose build).",
        )
    )
    body_parts.append(
        bullet_item(
            "What you'd add next:",
            "Run live docker compose up --build smoke validation on a container host, attach an approved OPENAI_API_KEY to benchmark live LLM accuracy in CI CSV artifacts, and back slowapi with Redis for multi-replica horizontal scaling.",
        )
    )
    body_parts.append(
        bullet_item(
            "What you learned:",
            "Working spec-first (SPEC.md + AGENTS.md) prevents uncontrolled AI edits; pure-JSON vector caching gives persistence without pickle deserialization risk; automated axe-core + Lighthouse catches subtle ARIA/contrast issues (like form role='tabpanel' and missing favicon 404s); and combining Pydantic schemas with deterministic fallbacks keeps AI features resilient offline.",
        )
    )

    # 8. How to run and what to attach
    body_parts.append(heading2("8. How to run and what to attach"))
    body_parts.append(paragraph([run_xml("How to run:", bold=True, size_half_pt=20, color="0F172A")], space_before=40, space_after=40))
    body_parts.append(bullet_item("Step 1:", "Install backend deps & run API: cd backend && pip install -r requirements.txt && uvicorn app.main:app --port 8000", prefix_bullet="1. "))
    body_parts.append(bullet_item("Step 2:", "Build frontend UI: cd frontend && npm ci && npm run build (FastAPI serves frontend/dist at http://127.0.0.1:8000/, or run npm run dev on port 5173).", prefix_bullet="2. "))
    body_parts.append(bullet_item("Step 3:", "Or run containerized via Docker (with Docker daemon running): docker compose up --build (Frontend http://localhost:3000, API health http://localhost:8000/health).", prefix_bullet="3. "))
    body_parts.append(bullet_item("Step 4:", "Verify full Day 20 suite & audits: cd backend && python -m pytest tests -v, python scripts/eval_report.py --output-dir reports, python scripts/security_audit.py, python -m pip_audit -r backend/requirements.txt, cd frontend && npm audit --audit-level=high, and python e2e/test_e2e.py.", prefix_bullet="4. "))

    body_parts.append(paragraph([run_xml("Attached evidence for Full Stack track:", bold=True, size_half_pt=20, color="0F172A")], space_before=100, space_after=60))
    body_parts.append(
        table_xml(
            ["Track", "Attach"],
            [
                [
                    "Full Stack",
                    "Repo (backend/, frontend/, AGENTS.md, docs/SPEC.md), test reports (pytest 16/16, AI eval 20/20 CSV/JSON in reports/, Playwright E2E 8/8), Lighthouse 100 & axe-core 0-violation reports, gated CI workflow (.github/workflows/ci.yml with pip-audit & npm audit), Docker setup (Dockerfile + docker-compose.yml), Security/Checkpoint/Final Review docs (docs/SECURITY_REVIEW.md, docs/MIDPOINT_CHECKPOINT.md, docs/FINAL_CAPSTONE_REVIEW.md, docs/AI_USAGE_LOG.md), and captured Day 19 & Day 20 screenshots below.",
                ]
            ],
            [2200, 7200],
        )
    )

    # Day 19 Baseline Screenshots Gallery (preserved continuation)
    body_parts.append(heading2("Captured Application & Verification Screenshots (Day 19 Core Flows)"))
    for rel_id, img_path, caption in images[1:9]:
        idx_num = int(rel_id.replace("rId", ""))
        body_parts.append(image_block(rel_id, idx_num, img_path, caption))

    # Day 20 Continuation Section
    body_parts.append(heading2("9. Day 20 Continuation — Checkpoint Closure, Hardening & Final Review"))

    body_parts.append(heading3("9.1 Day 19 -> Day 20 Midpoint Checkpoint Actions Closed"))
    body_parts.append(
        table_xml(
            ["Checkpoint Action", "Implemented Solution", "Measured Verification", "Status"],
            [
                [
                    "Action 1: Persistent Vector Index & CI Eval Artifacts",
                    "SHA-256 keyed memory + JSON disk TF-IDF cache (kb_index_cache.json, zero pickle) + eval_report.py CSV/JSON export & CI artifact upload",
                    "test_kb_persistent_cache_reload_and_invalidation PASSED; disk reload 69.94 -> 26.94 ms (9.08 ms mem); 20/20 eval CSV/JSON saved",
                    "Closed",
                ],
                [
                    "Action 2: Container Validation & CI Dependency Audits",
                    "Added pip-audit, npm audit --audit-level=high, and docker compose build to .github/workflows/ci.yml + prod JWT_SECRET_KEY startup guard",
                    "pip-audit: 0 vulns; npm audit: 0 vulns (70 pkgs); docker compose config --quiet exit 0 (daemon offline locally)",
                    "Closed (Daemon Note Logged)",
                ],
                [
                    "Action 3: Rate Limiting & Lighthouse >= 95 Accessibility",
                    "Added slowapi 429 rate limits on /api/auth/login & /api/ai/triage + skip link, WCAG contrast, WAI-ARIA tabpanel fix, Escape modal & table captions",
                    "test_rate_limiting_login_and_ai_triage_returns_429 PASSED; Lighthouse 100 A11y / 100 BP / 100 SEO; axe-core 0 violations (5 screens)",
                    "Closed",
                ],
            ],
            [2100, 2900, 2900, 1500],
        )
    )

    body_parts.append(heading3("9.2 Final Specialization Knowledge Exam & Technical Defense Q&A"))
    body_parts.append(
        bullet_item(
            "Q1 — AI feature is slow; three places to look:",
            "Check (1) OpenTelemetry spans & /api/metrics (ai_p95_ms, input/output tokens), (2) external LLM network/timeout or 429 retry delays, and (3) DB queries or vector index rebuilds (mitigated via kb_index_cache.json; consider streaming or caching).",
        )
    )
    body_parts.append(
        bullet_item(
            "Q2 — Test catching missing endpoint authorization:",
            "Negative RBAC/IDOR integration test verifying unauthenticated callers get 401 and lower-privilege or non-owner users (employee accessing another user's ticket or /api/metrics) receive 403 Forbidden.",
        )
    )
    body_parts.append(
        bullet_item(
            "Q3 — Keeping AI-assisted changes reviewable:",
            "Follow spec-first workflow (SPEC.md + AGENTS.md), use Plan Mode before editing, keep scoped diffs/PRs, verify with automated tests + SAST, and record AI vs human edits in AI_USAGE_LOG.md.",
        )
    )
    body_parts.append(
        bullet_item(
            "Q4 — Prototype ready for demo vs production:",
            "Demo-ready when happy paths work with synthetic data, but not production-ready until security hardening (rate limits, prod secrets, SAST/dependency gates, observability, container/DB scaling) is completed.",
        )
    )
    body_parts.append(
        bullet_item(
            "Live Technical Defense Readiness (Design / Test / Security):",
            "Prepared 10-minute walkthrough covering zero-pickle JSON vector caching + deterministic fallback (Design), test_rbac_idor_and_ticket_lifecycle + test_rate_limiting (Test), and PII masking + <ticket_input> delimiters + static ? SQL + prod JWT guard (Security).",
        )
    )

    body_parts.append(heading3("9.3 Role-Specific Competency Evidence (Before vs After) & 30-Day IDP"))
    body_parts.append(
        table_xml(
            ["Critical / Core Competency", "Self (0–5)", "Capstone Evidence Artifact", "Reviewer"],
            [
                ["AI-assisted full-stack implementation *", "4", "SPEC.md, AGENTS.md, AI_USAGE_LOG.md, scoped Day 19/20 commits", "Pending"],
                ["Backend API & database design *", "4", "SQLite migrations, SLA engine, RFC 7807 errors, static ? SQL", "Pending"],
                ["Frontend engineering", "4", "React 19 + TS SPA; Lighthouse 100 A11y/BP/SEO; 0 axe violations", "Pending"],
                ["Secure coding & authentication *", "4", "bcrypt, HS256 JWT, RBAC 401/403, PII mask, slowapi 429, prod guard", "Pending"],
                ["Automated testing (unit, integration, E2E) *", "4", "16/16 pytest, 20-case AI eval CSV/JSON, Playwright E2E 8/8", "Pending"],
                ["LLM/agent integration & CI/CD observability", "4", "OpenAI + fallback, JSON TF-IDF cache, OTel, Docker, gated CI", "Pending"],
            ],
            [2700, 1100, 4200, 1400],
        )
    )
    body_parts.append(
        bullet_item(
            "30-Day Individual Development Plan (IDP):",
            "Strengths: spec-first RBAC/security discipline and end-to-end automated verification (pytest + Playwright + Lighthouse + audits). Growth focus: validate live docker compose up --build on a running daemon with Redis-backed slowapi storage and benchmark a live funded OpenAI/Azure OpenAI endpoint in CI within a 30-day live project stretch assignment.",
        )
    )

    body_parts.append(heading3("9.4 Day 20 Hardening, Audit & Accessibility Verification Screenshots"))
    for rel_id, img_path, caption in images[9:]:
        idx_num = int(rel_id.replace("rId", ""))
        body_parts.append(image_block(rel_id, idx_num, img_path, caption))

    # Before you submit checklist
    body_parts.append(heading2("Before you submit"))
    checklist = [
        "All sections filled, hints deleted",
        "Numbers are real and checked",
        "Only made-up or public data; no passwords or API keys",
        "Repo/project link works",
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
        f'<Relationship Id="rIdRepo" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink" Target="{esc(REPO_URL)}" TargetMode="External"/>',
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
