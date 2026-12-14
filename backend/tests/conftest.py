"""Shared pytest fixtures for isolated test database and TestClient."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.ai_service import clear_kb_index_cache
from app.db import init_db
from app.main import create_app
from app.observability import reset_runtime_metrics


@pytest.fixture()
def test_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """Create a FastAPI TestClient backed by a fresh temporary SQLite database."""
    db_file = tmp_path / "test_supportdesk.db"
    monkeypatch.setenv("DATABASE_PATH", str(db_file))
    monkeypatch.setenv("JWT_SECRET_KEY", "test-only-signing-secret-must-be-at-least-32-bytes")
    monkeypatch.setenv("OPENAI_API_KEY", "")
    monkeypatch.setenv("APP_ENV", "test")

    reset_runtime_metrics()
    clear_kb_index_cache()
    init_db(str(db_file))
    app = create_app()
    with TestClient(app) as client:
        yield client


def login_token(client: TestClient, email: str, password: str | None = None) -> str:
    """Helper to authenticate a seeded demo user and return bearer token."""
    pwd = password or os.getenv("DEMO_SEED_CREDENTIAL", "DemoPass#2026")
    resp = client.post("/api/auth/login", json={"email": email, "password": pwd})
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]
