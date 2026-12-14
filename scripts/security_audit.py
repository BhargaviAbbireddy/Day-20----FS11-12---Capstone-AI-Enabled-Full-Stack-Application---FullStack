"""Lightweight deterministic SAST and secret hygiene check for SupportDesk AI."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCAN_DIRS = [ROOT / "backend" / "app", ROOT / "frontend" / "src"]

PATTERNS: list[tuple[str, str, re.Pattern[str]]] = [
    ("CRITICAL", "Hardcoded OpenAI/Provider API Key", re.compile(r"sk-[A-Za-z0-9]{20,}")),
    ("CRITICAL", "Unsafe SQL string formatting", re.compile(r'f["\']\s*(?:SELECT|INSERT|UPDATE|DELETE)\b', re.IGNORECASE)),
    ("HIGH", "Subprocess shell=True usage", re.compile(r"shell\s*=\s*True")),
    ("HIGH", "Dynamic eval/exec usage", re.compile(r"\b(?:eval|exec)\s*\(")),
    ("HIGH", "Weak MD5/SHA1 password hashing", re.compile(r"hashlib\.(?:md5|sha1)\b")),
    ("MEDIUM", "Wildcard CORS allow_origins=['*']", re.compile(r'allow_origins\s*=\s*\[\s*["\']\*["\']\s*\]')),
]


def run_scan() -> int:
    findings: list[str] = []
    files_scanned = 0

    for base_dir in SCAN_DIRS:
        if not base_dir.exists():
            continue
        for path in sorted(base_dir.rglob("*")):
            if not path.is_file() or path.suffix not in {".py", ".ts", ".tsx"}:
                continue
            files_scanned += 1
            text = path.read_text(encoding="utf-8")
            for idx, line in enumerate(text.splitlines(), start=1):
                for severity, label, regex in PATTERNS:
                    if regex.search(line):
                        rel = path.relative_to(ROOT)
                        findings.append(f"[{severity}] {label} at {rel}:{idx}")

    print(f"SAST Scan Complete: {files_scanned} source files scanned.")
    if findings:
        for item in findings:
            print(" -", item)
        return 1

    print("0 Critical / High / Medium findings detected.")
    return 0


if __name__ == "__main__":
    sys.exit(run_scan())
