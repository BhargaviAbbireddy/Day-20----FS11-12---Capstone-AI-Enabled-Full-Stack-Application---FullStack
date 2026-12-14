"""SQLite persistence layer, schema migrations, and synthetic seed data."""

from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Iterator

from .config import get_settings
from .security import hash_password

MIGRATIONS: list[tuple[str, str]] = [
    (
        "001_initial_schema",
        """
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version TEXT PRIMARY KEY,
            applied_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('employee', 'agent')),
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS tickets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            category TEXT NOT NULL CHECK(category IN ('hardware', 'software', 'network', 'access', 'facilities', 'other')),
            priority TEXT NOT NULL CHECK(priority IN ('low', 'medium', 'high', 'critical')),
            status TEXT NOT NULL CHECK(status IN ('open', 'in_progress', 'resolved', 'closed')),
            sla_due_at TEXT NOT NULL,
            ai_suggested_category TEXT,
            ai_suggested_priority TEXT,
            ai_confidence REAL,
            ai_overridden INTEGER NOT NULL DEFAULT 0,
            created_by INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY (created_by) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS comments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticket_id INTEGER NOT NULL,
            author_id INTEGER NOT NULL,
            body TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (ticket_id) REFERENCES tickets(id) ON DELETE CASCADE,
            FOREIGN KEY (author_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS kb_articles (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            category TEXT NOT NULL,
            content TEXT NOT NULL,
            resolution_steps TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS ai_telemetry (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            endpoint TEXT NOT NULL,
            model_used TEXT NOT NULL,
            fallback_used INTEGER NOT NULL,
            latency_ms REAL NOT NULL,
            input_tokens INTEGER NOT NULL,
            output_tokens INTEGER NOT NULL,
            estimated_cost_usd REAL NOT NULL,
            masked_pii_count INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        );
        """,
    ),
]


def get_connection(db_path: str | None = None) -> sqlite3.Connection:
    """Open a configured SQLite connection with foreign keys and Row factory enabled."""
    target = db_path or get_settings().database_path
    Path(target).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(target, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def get_db() -> Iterator[sqlite3.Connection]:
    """FastAPI dependency yielding a per-request SQLite connection."""
    conn = get_connection()
    try:
        yield conn
    finally:
        conn.close()


def init_db(db_path: str | None = None) -> None:
    """Apply versioned schema migrations and seed synthetic data if empty."""
    conn = get_connection(db_path)
    try:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS schema_migrations (version TEXT PRIMARY KEY, applied_at TEXT NOT NULL);"
        )
        applied = {
            row["version"]
            for row in conn.execute("SELECT version FROM schema_migrations;").fetchall()
        }
        now_iso = datetime.now(timezone.utc).isoformat()
        for version, sql in MIGRATIONS:
            if version not in applied:
                conn.executescript(sql)
                conn.execute(
                    "INSERT INTO schema_migrations (version, applied_at) VALUES (?, ?);",
                    (version, now_iso),
                )
        conn.commit()
        seed_database(conn)
    finally:
        conn.close()


def seed_database(conn: sqlite3.Connection) -> None:
    """Insert synthetic demo users, KB articles, tickets, comments, and telemetry."""
    user_count = conn.execute("SELECT COUNT(*) FROM users;").fetchone()[0]
    if user_count > 0:
        return

    now = datetime.now(timezone.utc)
    demo_pass = os.getenv("DEMO_SEED_CREDENTIAL", "DemoPass#2026")
    hashed = hash_password(demo_pass)

    users = [
        ("Ananya Rao (Employee)", "ananya@demo.local", hashed, "employee", (now - timedelta(days=10)).isoformat()),
        ("Vikram Mehta (Agent)", "vikram@demo.local", hashed, "agent", (now - timedelta(days=12)).isoformat()),
        ("Rohan Kulkarni (Employee)", "rohan@demo.local", hashed, "employee", (now - timedelta(days=8)).isoformat()),
    ]
    conn.executemany(
        "INSERT INTO users (name, email, password_hash, role, created_at) VALUES (?, ?, ?, ?, ?);",
        users,
    )

    kb_articles = [
        (
            "KB-101",
            "VPN Disconnects Frequently on Windows 11",
            "network",
            "Corporate AnyConnect / WireGuard VPN drops every 10 minutes on Windows laptops due to power-saving Wi-Fi adapter settings or stale DNS cache.",
            "1. Open Device Manager -> Network Adapters -> disable 'Allow the computer to turn off this device to save power'. 2. Run ipconfig /flushdns. 3. Reconnect using the primary gateway vpn-blr.demo.local.",
        ),
        (
            "KB-102",
            "Okta MFA Reset and SSO Account Unlock",
            "access",
            "Employees who changed phones or entered wrong 2FA codes 5 times get locked out of SSO and Jira/GitHub access.",
            "1. Verify employee identity via manager Slack confirmation. 2. Trigger MFA factor reset in IAM Admin Console. 3. Ask user to re-enroll Authenticator within 15 minutes.",
        ),
        (
            "KB-103",
            "Laptop Overheating, Fan Noise, or Battery Drain",
            "hardware",
            "Workstation laptop battery drops below 2 hours or thermal throttles during video calls and Docker builds.",
            "1. Run hardware diagnostic tool from BIOS/UEFI. 2. Check background high-CPU processes. 3. Book hardware desk pickup for thermal paste service or replacement battery.",
        ),
        (
            "KB-104",
            "Docker Desktop Permission or Port 8000 Conflict",
            "software",
            "Local development environment fails to bind port 8000 or shows Docker socket permission denied on Windows/WSL2.",
            "1. Run 'netstat -ano | findstr :8000' to stop stale processes. 2. Restart WSL2 via 'wsl --shutdown'. 3. Re-enable WSL integration in Docker Desktop settings.",
        ),
        (
            "KB-105",
            "Conference Room AV / HDMI Display Not Detecting Laptop",
            "facilities",
            "Meeting room projector or TV shows No Signal when USB-C/HDMI cable is connected.",
            "1. Select HDMI-2 input on room wall panel. 2. Re-seat the USB-C adapter firmly. 3. Press Win+P and switch display mode to Duplicate or Extend.",
        ),
        (
            "KB-106",
            "Badge Access Request for Building B Server Lab",
            "facilities",
            "Access card beeps red at Building B floor 3 restricted doors or late-evening entry.",
            "1. Submit manager-approved facility access form. 2. Facilities team updates card profile within 4 business hours. 3. Tap badge at main lobby reader to sync.",
        ),
        (
            "KB-107",
            "Pytest or Python Virtualenv Dependency Resolution Failure",
            "software",
            "Installing packages or running pytest fails with missing module or SSL certificate error on corporate Wi-Fi.",
            "1. Activate project venv or use uv sync. 2. Confirm SSL_CERT_FILE points to corporate root bundle if behind proxy. 3. Re-run pytest -v.",
        ),
        (
            "KB-108",
            "Production API Returning 502 Bad Gateway / Database Lock",
            "network",
            "Critical service outage or API gateway 502 error blocking engineering and customer teams.",
            "1. Page on-call SRE immediately. 2. Inspect container health logs and database connection pool saturation. 3. Roll back recent deployment if error rate exceeds 5%.",
        ),
    ]
    conn.executemany(
        "INSERT INTO kb_articles (id, title, category, content, resolution_steps) VALUES (?, ?, ?, ?, ?);",
        kb_articles,
    )

    tickets = [
        (
            "VPN disconnects every 10 minutes during standup",
            "Whenever I join the morning call on office Wi-Fi, AnyConnect drops and asks for re-authentication.",
            "network",
            "high",
            "open",
            (now - timedelta(hours=2)).isoformat(),  # Deliberately overdue to demonstrate SLA alerting
            "network",
            "high",
            0.91,
            0,
            1,
            (now - timedelta(hours=10)).isoformat(),
            (now - timedelta(hours=10)).isoformat(),
        ),
        (
            "Locked out of Okta MFA after phone upgrade",
            "Got a new mobile device yesterday and now SSO rejects my verification code. Cannot access GitHub or LMS.",
            "access",
            "critical",
            "in_progress",
            (now + timedelta(hours=2)).isoformat(),
            "access",
            "critical",
            0.95,
            0,
            1,
            (now - timedelta(hours=2)).isoformat(),
            (now - timedelta(hours=1)).isoformat(),
        ),
        (
            "Laptop USB-C port sparks and stops charging",
            "Left-side Thunderbolt port stopped charging my workstation and smells hot when plugged in.",
            "hardware",
            "critical",
            "open",
            (now + timedelta(hours=3)).isoformat(),
            "hardware",
            "critical",
            0.94,
            0,
            3,
            (now - timedelta(hours=1)).isoformat(),
            (now - timedelta(hours=1)).isoformat(),
        ),
        (
            "Projector in Orion Meeting Room shows No Signal",
            "HDMI cable in Orion 4F room is loose and wall switch flickers during demos.",
            "facilities",
            "medium",
            "resolved",
            (now + timedelta(hours=12)).isoformat(),
            "facilities",
            "medium",
            0.88,
            0,
            1,
            (now - timedelta(days=1)).isoformat(),
            (now - timedelta(hours=6)).isoformat(),
        ),
        (
            "Need read access to analytics staging Postgres",
            "Working on Q4 reporting dashboards and need read-only DB credentials for staging.",
            "access",
            "low",
            "resolved",
            (now + timedelta(hours=40)).isoformat(),
            "access",
            "medium",
            0.79,
            1,
            3,
            (now - timedelta(days=2)).isoformat(),
            (now - timedelta(days=1)).isoformat(),
        ),
        (
            "Docker Compose fails on port 8000 in Windows WSL2",
            "Seeing bind address already in use when starting local FastAPI backend container.",
            "software",
            "medium",
            "closed",
            (now + timedelta(hours=24)).isoformat(),
            "software",
            "medium",
            0.89,
            0,
            1,
            (now - timedelta(days=4)).isoformat(),
            (now - timedelta(days=3)).isoformat(),
        ),
    ]
    conn.executemany(
        """
        INSERT INTO tickets (
            title, description, category, priority, status, sla_due_at,
            ai_suggested_category, ai_suggested_priority, ai_confidence, ai_overridden,
            created_by, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """,
        tickets,
    )

    comments = [
        (2, 2, "Triggered Okta MFA reset link. Waiting for Ananya to re-enroll new Authenticator device.", (now - timedelta(minutes=45)).isoformat()),
        (4, 2, "Replaced faulty HDMI coupler in Orion 4F and verified laptop projection works.", (now - timedelta(hours=6)).isoformat()),
        (6, 2, "Cleared stale uvicorn PID and verified docker compose up succeeds cleanly.", (now - timedelta(days=3)).isoformat()),
    ]
    conn.executemany(
        "INSERT INTO comments (ticket_id, author_id, body, created_at) VALUES (?, ?, ?, ?);",
        comments,
    )

    telemetry_seed = [
        ("/api/ai/triage", "fallback-rule-engine-v1", 1, 3.8, 118, 54, 0.0, 0, (now - timedelta(hours=3)).isoformat()),
        ("/api/ai/triage", "fallback-rule-engine-v1", 1, 4.2, 142, 61, 0.0, 1, (now - timedelta(hours=2)).isoformat()),
    ]
    conn.executemany(
        """
        INSERT INTO ai_telemetry (
            endpoint, model_used, fallback_used, latency_ms,
            input_tokens, output_tokens, estimated_cost_usd, masked_pii_count, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
        """,
        telemetry_seed,
    )
    conn.commit()
