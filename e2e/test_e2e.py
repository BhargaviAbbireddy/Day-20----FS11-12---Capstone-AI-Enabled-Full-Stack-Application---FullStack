"""Playwright E2E tests and live screenshot capture for SupportDesk AI."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT / "backend"
FRONTEND_DIR = ROOT / "frontend"
SCREENSHOTS_DIR = ROOT / "screenshots"
APP_URL = "http://127.0.0.1:8000"


def wait_for_url(url: str, timeout_s: float = 45.0) -> None:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2.0) as resp:
                if resp.status < 500:
                    return
        except Exception:
            time.sleep(0.4)
    raise RuntimeError(f"Timed out waiting for {url}")


def main() -> int:
    SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
    if not (FRONTEND_DIR / "dist" / "index.html").is_file():
        raise RuntimeError("frontend/dist/index.html missing. Run 'npm.cmd run build' in frontend/ first.")

    with tempfile.TemporaryDirectory() as tmp_dir:
        db_path = Path(tmp_dir) / "e2e_supportdesk.db"
        env = os.environ.copy()
        env["DATABASE_PATH"] = str(db_path)
        env["JWT_SECRET_KEY"] = "e2e-test-secret-key-at-least-32-bytes-long"
        env["OPENAI_API_KEY"] = ""
        env["APP_ENV"] = "e2e"

        backend_log = open(Path(tmp_dir) / "backend.log", "w", encoding="utf-8")
        backend_proc = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "app.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                "8000",
            ],
            cwd=str(BACKEND_DIR),
            env=env,
            stdout=backend_log,
            stderr=subprocess.STDOUT,
        )

        try:
            wait_for_url(f"{APP_URL}/health")
            wait_for_url(APP_URL)

            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                context = browser.new_context(
                    viewport={"width": 1366, "height": 840},
                    device_scale_factor=2,
                )
                page = context.new_page()

                # 1. Render crisp Architecture Diagram PNG directly from inline SVG
                svg_markup = (ROOT / "docs" / "architecture.svg").read_text(encoding="utf-8")
                arch_page = browser.new_page(viewport={"width": 1160, "height": 680}, device_scale_factor=2)
                arch_page.set_content(
                    f"""
                    <html><body style="margin:0;background:#ffffff;display:flex;justify-content:center;align-items:center;padding:12px;">
                      {svg_markup}
                    </body></html>
                    """
                )
                arch_page.wait_for_timeout(200)
                arch_page.screenshot(path=str(SCREENSHOTS_DIR / "01_architecture_diagram.png"), full_page=True)
                arch_page.close()

                # 2. Load Login Page + Negative invalid login check
                page.goto(APP_URL, wait_until="networkidle")
                expect(page.get_by_role("heading", name="SupportDesk AI")).to_be_visible()
                page.screenshot(path=str(SCREENSHOTS_DIR / "02_login_screen.png"))

                page.get_by_label("Work Email").fill("ananya@demo.local")
                page.get_by_label("Password").fill("wrong-password")
                page.get_by_role("button", name="Sign In").click()
                expect(page.get_by_role("alert")).to_contain_text("Email or password is incorrect")

                # 3. Employee Login Flow
                page.get_by_role("button", name="Fill Employee (Ananya)").click()
                page.get_by_role("button", name="Sign In").click()
                expect(page.get_by_role("heading", name="My Tickets")).to_be_visible()
                expect(page.get_by_text("VPN disconnects every 10 minutes during standup")).to_be_visible()
                page.screenshot(path=str(SCREENSHOTS_DIR / "03_employee_dashboard.png"))

                # 4. Create Ticket + AI Triage + PII Masking + Human Override
                page.get_by_role("button", name="+ New Ticket").click()
                page.get_by_label("Issue Title").fill("Wi-Fi drops on laptop after VPN reconnect")
                page.get_by_label("Description").fill(
                    "AnyConnect gateway drops DNS on Windows 11. Contact me at bhargavi.test@demo.local or 555-234-5678."
                )
                page.get_by_role("button", name="✨ AI Suggest Category & Priority").click()
                expect(page.get_by_text("AI Suggestion: NETWORK")).to_be_visible()
                expect(page.get_by_text("PII Masked: 2 item(s)")).to_be_visible()
                page.screenshot(path=str(SCREENSHOTS_DIR / "04_ai_triage_pii_masking.png"))

                # Submit new ticket
                page.get_by_role("button", name="Submit Ticket").click()
                expect(page.get_by_role("heading", name="Wi-Fi drops on laptop after VPN reconnect")).to_be_visible()

                # Add a comment as employee
                page.get_by_label("Add a comment").fill("Attached local DNS flush logs for agent review.")
                page.get_by_role("button", name="Post").click()
                expect(page.get_by_text("Attached local DNS flush logs for agent review.")).to_be_visible()

                # 5. KB Assistant (RAG) Search + Persistent Cache + Out-of-scope check
                page.get_by_role("button", name="KB Assistant").click()
                page.get_by_label("Search knowledge base").fill("VPN disconnects every 10 minutes on Windows")
                page.get_by_role("button", name="Search KB").click()
                expect(page.get_by_text("KB-101")).to_be_visible()
                expect(page.get_by_text("Index: rebuilt")).to_be_visible()
                page.get_by_role("button", name="Search KB").click()
                expect(page.get_by_text("Index: memory")).to_be_visible()
                page.screenshot(path=str(SCREENSHOTS_DIR / "05_kb_rag_search.png"))

                # Out-of-scope verification
                page.get_by_role("button", name="Cafeteria espresso machine recipe").click()
                expect(page.get_by_text("No matching knowledge base article found")).to_be_visible()

                # Verify Employee cannot see Observability tab (RBAC UI check)
                expect(page.get_by_role("button", name="Observability")).to_have_count(0)

                # 6. Sign Out -> Agent Login -> Status Transition -> Observability Dashboard
                page.get_by_role("button", name="Sign Out").click()
                page.get_by_role("button", name="Fill Agent (Vikram)").click()
                page.get_by_role("button", name="Sign In").click()
                expect(page.get_by_role("heading", name="All Organization Tickets")).to_be_visible()
                expect(page.get_by_role("heading", name="Wi-Fi drops on laptop after VPN reconnect")).to_be_visible()
                page.screenshot(path=str(SCREENSHOTS_DIR / "06_agent_ticket_queue.png"))

                # Transition newly created ticket from open -> in_progress
                page.get_by_role("button", name="Mark in progress").click()
                expect(page.locator(".detail-panel .status-in_progress")).to_be_visible()

                # Inspect Observability Metrics Panel
                page.get_by_role("button", name="Observability").click()
                expect(page.get_by_role("heading", name="Observability, Latency & LLM Cost Telemetry")).to_be_visible()
                expect(page.get_by_text("/api/ai/triage").first).to_be_visible()
                page.screenshot(path=str(SCREENSHOTS_DIR / "07_agent_observability.png"))

                # 7. Verify live OpenAPI schema (/openapi.json) & render API specification view
                with urllib.request.urlopen(f"{APP_URL}/openapi.json", timeout=5.0) as resp:
                    import json as _json
                    openapi_doc = _json.loads(resp.read().decode("utf-8"))
                assert openapi_doc["info"]["title"] == "SupportDesk AI — Capstone API"
                rows_html = []
                method_colors = {"get": "#2563eb", "post": "#16a34a", "patch": "#d97706", "delete": "#dc2626"}
                for path, methods in openapi_doc["paths"].items():
                    for method, meta in methods.items():
                        color = method_colors.get(method.lower(), "#475569")
                        summary = meta.get("summary", "")
                        rows_html.append(
                            f"<div style='display:flex;align-items:center;gap:14px;padding:10px 14px;border:1px solid #e2e8f0;border-radius:8px;background:#f8fafc;'>"
                            f"<span style='min-width:68px;text-align:center;font-weight:700;font-size:12px;padding:4px 8px;border-radius:6px;color:#fff;background:{color};text-transform:uppercase;'>{method}</span>"
                            f"<code style='font-weight:700;font-size:13px;color:#0f172a;min-width:290px;'>{path}</code>"
                            f"<span style='font-size:13px;color:#475569;'>{summary}</span>"
                            f"</div>"
                        )
                docs_page = browser.new_page(viewport={"width": 1160, "height": 820}, device_scale_factor=2)
                docs_page.set_content(
                    f"""
                    <html><body style="font-family:Segoe UI,Arial,sans-serif;background:#ffffff;color:#0f172a;margin:0;padding:28px 36px;">
                      <div style="display:flex;justify-content:space-between;align-items:center;border-bottom:2px solid #e2e8f0;padding-bottom:14px;margin-bottom:18px;">
                        <div>
                          <h1 style="margin:0;font-size:22px;">{openapi_doc['info']['title']} <span style="font-size:13px;background:#dbeafe;color:#1e40af;padding:3px 9px;border-radius:999px;vertical-align:middle;">v{openapi_doc['info']['version']}</span></h1>
                          <p style="margin:4px 0 0;color:#475569;font-size:13px;">Live OpenAPI 3.1 Contract served at /openapi.json ({len(rows_html)} verified endpoints)</p>
                        </div>
                        <span style="font-family:monospace;font-size:12px;background:#dcfce7;color:#166534;padding:5px 10px;border-radius:6px;font-weight:700;">HTTP 200 OK</span>
                      </div>
                      <div style="display:flex;flex-direction:column;gap:8px;">{''.join(rows_html)}</div>
                    </body></html>
                    """
                )
                docs_page.screenshot(path=str(SCREENSHOTS_DIR / "08_openapi_endpoints.png"), full_page=True)
                docs_page.close()

                browser.close()
                print("Playwright E2E tests and screenshot capture PASSED (8/8 screenshots saved).")
                return 0
        finally:
            backend_proc.terminate()
            try:
                backend_proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                backend_proc.kill()
            backend_log.close()


if __name__ == "__main__":
    sys.exit(main())
