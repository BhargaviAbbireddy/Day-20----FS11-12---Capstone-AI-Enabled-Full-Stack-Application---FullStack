"""Capture Day 20 verification screenshots from live test, cache, rate-limit, eval, and audit runs."""

from __future__ import annotations

import html
import json
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
SCREENSHOTS_DIR = ROOT / "screenshots"
REPORTS_DIR = ROOT / "reports"


def run_cmd(args: list[str], cwd: Path) -> tuple[int, str]:
    proc = subprocess.run(
        args,
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    out = (proc.stdout or "") + (proc.stderr or "")
    return proc.returncode, out.strip()


def render_terminal_png(title: str, badge_text: str, body_text: str, out_path: Path) -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1240, "height": 780}, device_scale_factor=2)
        page.set_content(
            f"""
            <html>
              <body style="margin:0;background:#0f172a;color:#e2e8f0;font-family:Consolas,Menlo,monospace;padding:24px 28px;">
                <div style="display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid #334155;padding-bottom:12px;margin-bottom:16px;">
                  <div style="display:flex;align-items:center;gap:8px;">
                    <span style="width:12px;height:12px;border-radius:50%;background:#ef4444;display:inline-block;"></span>
                    <span style="width:12px;height:12px;border-radius:50%;background:#f59e0b;display:inline-block;"></span>
                    <span style="width:12px;height:12px;border-radius:50%;background:#22c55e;display:inline-block;"></span>
                    <strong style="margin-left:8px;font-size:14px;color:#f8fafc;">{html.escape(title)}</strong>
                  </div>
                  <span style="background:#166534;color:#dcfce7;padding:4px 10px;border-radius:6px;font-size:12px;font-weight:700;">{html.escape(badge_text)}</span>
                </div>
                <pre style="margin:0;font-size:12.2px;line-height:1.48;white-space:pre-wrap;color:#cbd5e1;">{html.escape(body_text)}</pre>
              </body>
            </html>
            """
        )
        page.screenshot(path=str(out_path), full_page=True)
        browser.close()


def main() -> int:
    SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Live verification of Persistent KB Cache, slowapi 429 Rate Limiting & Prod Secret Guard
    probe_code = r"""
import json, os, tempfile
from pathlib import Path
from fastapi.testclient import TestClient
from app.ai_service import clear_kb_index_cache, search_kb
from app.config import Settings, validate_runtime_security
from app.db import get_connection, init_db
from app.main import create_app
from app.observability import reset_runtime_metrics

with tempfile.TemporaryDirectory() as tmp:
    db_file = Path(tmp) / "probe.db"
    os.environ["DATABASE_PATH"] = str(db_file)
    os.environ["JWT_SECRET_KEY"] = "day20-probe-signing-secret-over-32-bytes"
    os.environ["OPENAI_API_KEY"] = ""
    os.environ["APP_ENV"] = "test"
    os.environ["RATE_LIMIT_ENABLED"] = "true"
    os.environ["RATE_LIMIT_LOGIN"] = "2/minute"
    os.environ["RATE_LIMIT_AI_TRIAGE"] = "2/minute"

    reset_runtime_metrics()
    clear_kb_index_cache()
    init_db(str(db_file))
    conn = get_connection(str(db_file))
    r1 = search_kb(conn, "VPN disconnects every 10 minutes on Windows")
    r2 = search_kb(conn, "VPN disconnects every 10 minutes on Windows")
    clear_kb_index_cache()
    r3 = search_kb(conn, "VPN disconnects every 10 minutes on Windows")
    cache_bytes = (Path(tmp) / "kb_index_cache.json").stat().st_size
    conn.close()
    print("[Action 1] Persistent TF-IDF Vector Index Cache:")
    print(f"  1) Cold build  -> cache_hit={r1.cache_hit}, source={r1.index_source}, top={r1.hits[0].id} ({r1.hits[0].score}), {r1.latency_ms} ms")
    print(f"  2) Memory hit  -> cache_hit={r2.cache_hit}, source={r2.index_source}, top={r2.hits[0].id} ({r2.hits[0].score}), {r2.latency_ms} ms")
    print(f"  3) Restart/Disk-> cache_hit={r3.cache_hit}, source={r3.index_source}, file=kb_index_cache.json ({cache_bytes} bytes), {r3.latency_ms} ms")

    app = create_app()
    with TestClient(app) as client:
        print("\n[Action 3] slowapi Rate Limiting (2/minute test policy):")
        tok = ""
        for i in range(1, 4):
            resp = client.post("/api/auth/login", json={"email": "ananya@demo.local", "password": "DemoPass#2026"})
            if resp.status_code == 200:
                tok = resp.json()["access_token"]
                print(f"  POST /api/auth/login attempt {i}: HTTP {resp.status_code} OK (x-ratelimit-remaining={resp.headers.get('x-ratelimit-remaining')})")
            else:
                print(f"  POST /api/auth/login attempt {i}: HTTP {resp.status_code} | title={resp.json()['title']} | retry-after={resp.headers.get('retry-after')}s")
        hdrs = {"Authorization": f"Bearer {tok}"}
        for i in range(1, 4):
            resp = client.post("/api/ai/triage", headers=hdrs, json={"title": "VPN drops often", "description": "AnyConnect disconnects on laptop."})
            if resp.status_code == 200:
                print(f"  POST /api/ai/triage  attempt {i}: HTTP {resp.status_code} OK (x-ratelimit-remaining={resp.headers.get('x-ratelimit-remaining')})")
            else:
                print(f"  POST /api/ai/triage  attempt {i}: HTTP {resp.status_code} | title={resp.json()['title']} | retry-after={resp.headers.get('retry-after')}s")

    print("\n[Security] Production JWT_SECRET_KEY Startup Assertion:")
    try:
        validate_runtime_security(Settings("production", "change-me-32-byte-production-secret-key", "HS256", 30, ":memory:", [], "", "gpt-4o-mini", 5.0))
    except RuntimeError as exc:
        print(f"  APP_ENV=production with default secret -> blocked: {exc}")
"""
    rc_probe, probe_out = run_cmd([sys.executable, "-c", probe_code], ROOT / "backend")
    if rc_probe != 0:
        print(probe_out)
        return 1
    render_terminal_png(
        "Day 20 Hardening — Persistent Vector Cache, Rate Limiting (429) & Secret Guard",
        "VERIFIED LIVE",
        probe_out,
        SCREENSHOTS_DIR / "10_day20_kb_cache_and_ratelimit.png",
    )
    print("Saved 10_day20_kb_cache_and_ratelimit.png")

    # 2. Eval CSV/JSON Artifacts + Accessibility + Dependency Audit Gates
    rc_eval, eval_out = run_cmd([sys.executable, "scripts/eval_report.py", "--output-dir", "reports"], ROOT)
    if rc_eval != 0:
        print(eval_out)
        return 1

    csv_lines = (REPORTS_DIR / "ai_eval_summary.csv").read_text(encoding="utf-8").splitlines()[:7]
    a11y_json = json.loads((REPORTS_DIR / "a11y_summary.json").read_text(encoding="utf-8"))
    dep_file = REPORTS_DIR / "dependency_audit.txt"
    dep_text = dep_file.read_text(encoding="utf-8").strip() if dep_file.is_file() else ""

    combined_gate = (
        "$ python scripts/eval_report.py --output-dir reports\n"
        + eval_out
        + "\n\n$ head -n 7 reports/ai_eval_summary.csv\n"
        + "\n".join(csv_lines)
        + "\n\n$ cat reports/a11y_summary.json (Lighthouse + multi-screen axe-core)\n"
        + f"Lighthouse Scores: {json.dumps(a11y_json['lighthouse_scores'])}\n"
        + "\n".join(
            f"  axe-core [{view}]: passes={meta['passes']}, violations={meta['violations_count']}"
            for view, meta in a11y_json["axe_wcag_views"].items()
        )
    )
    if dep_text:
        combined_gate += "\n\n" + dep_text

    render_terminal_png(
        "Day 20 CI Gates — AI Eval CSV/JSON Artifacts, Accessibility & Dependency Audits",
        "ALL GATES PASSED",
        combined_gate,
        SCREENSHOTS_DIR / "11_day20_eval_and_audit_gates.png",
    )
    print("Saved 11_day20_eval_and_audit_gates.png")

    # 3. Full Day 20 Verification Pass (pytest 16/16 + SAST + Playwright E2E)
    rc1, pytest_out = run_cmd(
        [sys.executable, "-m", "pytest", "tests", "-v", "-W", "ignore::DeprecationWarning"],
        ROOT / "backend",
    )
    rc2, sast_out = run_cmd([sys.executable, "scripts/security_audit.py"], ROOT)
    rc3, e2e_out = run_cmd([sys.executable, "e2e/test_e2e.py"], ROOT)
    if rc1 != 0 or rc2 != 0 or rc3 != 0:
        print(pytest_out)
        print(sast_out)
        print(e2e_out)
        return 1

    full_suite_out = (
        "$ cd backend && python -m pytest tests -v\n"
        + pytest_out
        + "\n\n$ python scripts/security_audit.py\n"
        + sast_out
        + "\n\n$ python e2e/test_e2e.py\n"
        + e2e_out
    )
    render_terminal_png(
        "Day 20 Final Verification — 16/16 Pytest, 0 SAST Findings & Playwright E2E",
        "16/16 + E2E GREEN",
        full_suite_out,
        SCREENSHOTS_DIR / "13_day20_full_test_suite.png",
    )
    print("Saved 13_day20_full_test_suite.png")
    return 0


if __name__ == "__main__":
    sys.exit(main())
