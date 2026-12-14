"""Capture a terminal-style PNG of real pytest, SAST, and AI eval command outputs."""

from __future__ import annotations

import html
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
SCREENSHOTS_DIR = ROOT / "screenshots"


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


def main() -> int:
    SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
    rc1, pytest_out = run_cmd([sys.executable, "-m", "pytest", "tests", "-v", "-W", "ignore::DeprecationWarning"], ROOT / "backend")
    rc2, eval_out = run_cmd([sys.executable, "scripts/eval_report.py"], ROOT)
    rc3, sast_out = run_cmd([sys.executable, "scripts/security_audit.py"], ROOT)

    if rc1 != 0 or rc2 != 0 or rc3 != 0:
        print(pytest_out)
        print(eval_out)
        print(sast_out)
        return 1

    combined = (
        "$ cd backend && python -m pytest tests -v\n"
        + pytest_out
        + "\n\n$ python scripts/eval_report.py\n"
        + eval_out
        + "\n\n$ python scripts/security_audit.py\n"
        + sast_out
    )

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1220, "height": 760}, device_scale_factor=2)
        page.set_content(
            f"""
            <html>
              <body style="margin:0;background:#0f172a;color:#e2e8f0;font-family:Consolas,Menlo,monospace;padding:24px 28px;">
                <div style="display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid #334155;padding-bottom:12px;margin-bottom:16px;">
                  <div style="display:flex;align-items:center;gap:8px;">
                    <span style="width:12px;height:12px;border-radius:50%;background:#ef4444;display:inline-block;"></span>
                    <span style="width:12px;height:12px;border-radius:50%;background:#f59e0b;display:inline-block;"></span>
                    <span style="width:12px;height:12px;border-radius:50%;background:#22c55e;display:inline-block;"></span>
                    <strong style="margin-left:8px;font-size:14px;color:#f8fafc;">Automated Test, AI Evaluation &amp; SAST Verification</strong>
                  </div>
                  <span style="background:#166534;color:#dcfce7;padding:4px 10px;border-radius:6px;font-size:12px;font-weight:700;">ALL CHECKS PASSED</span>
                </div>
                <pre style="margin:0;font-size:12.5px;line-height:1.5;white-space:pre-wrap;color:#cbd5e1;">{html.escape(combined)}</pre>
              </body>
            </html>
            """
        )
        page.screenshot(path=str(SCREENSHOTS_DIR / "09_test_and_security_run.png"), full_page=True)
        browser.close()

    print("Saved 09_test_and_security_run.png")
    print(eval_out)
    print(sast_out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
