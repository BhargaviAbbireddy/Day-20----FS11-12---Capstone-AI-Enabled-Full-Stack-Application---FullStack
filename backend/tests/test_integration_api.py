"""Integration tests covering auth, RBAC/IDOR, tickets, AI triage, KB, and metrics."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.ai_service import clear_kb_index_cache
from app.db import init_db
from app.main import create_app
from app.observability import reset_runtime_metrics
from conftest import login_token


def test_health_endpoint(test_client: TestClient):
    resp = test_client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["database"] == "connected"
    assert "X-Request-ID" in resp.headers


def test_auth_login_and_least_privilege_registration(test_client: TestClient):
    # Unauthenticated request returns 401
    unauth = test_client.get("/api/tickets")
    assert unauth.status_code == 401

    # Invalid password returns 401 Problem Details
    bad = test_client.post(
        "/api/auth/login",
        json={"email": "ananya@demo.local", "password": "wrong-password"},
    )
    assert bad.status_code == 401

    # Registration enforces least privilege (ignores attempt to self-assign agent)
    reg = test_client.post(
        "/api/auth/register",
        json={
            "name": "Priya Nair",
            "email": "priya@demo.local",
            "password": "SafeUser#2026",
            "role": "agent",
        },
    )
    assert reg.status_code == 201
    assert reg.json()["user"]["role"] == "employee"


def test_rbac_idor_and_ticket_lifecycle(test_client: TestClient):
    emp_token = login_token(test_client, "ananya@demo.local")
    other_token = login_token(test_client, "rohan@demo.local")
    agent_token = login_token(test_client, "vikram@demo.local")

    emp_headers = {"Authorization": f"Bearer {emp_token}"}
    other_headers = {"Authorization": f"Bearer {other_token}"}
    agent_headers = {"Authorization": f"Bearer {agent_token}"}

    # Employee creates ticket
    create_resp = test_client.post(
        "/api/tickets",
        headers=emp_headers,
        json={
            "title": "Laptop battery drains in 30 minutes",
            "description": "Battery drops from 100% to 10% quickly during build tasks.",
            "category": "hardware",
            "priority": "high",
            "ai_suggested_category": "hardware",
            "ai_suggested_priority": "high",
            "ai_confidence": 0.86,
            "ai_overridden": False,
        },
    )
    assert create_resp.status_code == 201
    ticket_id = create_resp.json()["id"]

    # Another employee cannot view or comment on this ticket (IDOR -> 403)
    idor_get = test_client.get(f"/api/tickets/{ticket_id}", headers=other_headers)
    assert idor_get.status_code == 403
    idor_comment = test_client.post(
        f"/api/tickets/{ticket_id}/comments",
        headers=other_headers,
        json={"body": "Trying unauthorized comment"},
    )
    assert idor_comment.status_code == 403

    # Employee cannot transition ticket status (403)
    emp_patch = test_client.patch(
        f"/api/tickets/{ticket_id}",
        headers=emp_headers,
        json={"status": "in_progress"},
    )
    assert emp_patch.status_code == 403

    # Employee cannot view agent observability metrics (403)
    emp_metrics = test_client.get("/api/metrics", headers=emp_headers)
    assert emp_metrics.status_code == 403

    # Agent transitions open -> in_progress -> resolved -> closed
    for next_status in ("in_progress", "resolved", "closed"):
        step = test_client.patch(
            f"/api/tickets/{ticket_id}",
            headers=agent_headers,
            json={"status": next_status},
        )
        assert step.status_code == 200
        assert step.json()["status"] == next_status

    # Invalid transition from closed -> open returns 422 Problem Details
    invalid_jump = test_client.patch(
        f"/api/tickets/{ticket_id}",
        headers=agent_headers,
        json={"status": "open"},
    )
    assert invalid_jump.status_code == 422
    assert invalid_jump.json()["title"] == "Invalid status transition"

    # Agent adds comment and reads paginated list
    comment_resp = test_client.post(
        f"/api/tickets/{ticket_id}/comments",
        headers=agent_headers,
        json={"body": "Scheduled battery replacement pickup at IT desk."},
    )
    assert comment_resp.status_code == 201

    list_resp = test_client.get(
        "/api/tickets?page=1&page_size=5&status=closed",
        headers=agent_headers,
    )
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] >= 1


def test_ai_triage_kb_and_metrics_endpoints(test_client: TestClient):
    emp_token = login_token(test_client, "ananya@demo.local")
    agent_token = login_token(test_client, "vikram@demo.local")

    triage_resp = test_client.post(
        "/api/ai/triage",
        headers={"Authorization": f"Bearer {emp_token}"},
        json={
            "title": "Okta MFA account locked out",
            "description": "Locked out after new phone setup. Call 555-333-4444 or email ananya@demo.local.",
        },
    )
    assert triage_resp.status_code == 200
    triage_data = triage_resp.json()
    assert triage_data["category"] == "access"
    assert triage_data["priority"] == "critical"
    assert triage_data["masked_pii_count"] == 2
    assert "[PHONE_REDACTED]" in triage_data["masked_preview"]

    kb_resp = test_client.post(
        "/api/ai/kb-search",
        headers={"Authorization": f"Bearer {emp_token}"},
        json={"query": "Docker port 8000 conflict on Windows WSL2", "top_k": 3},
    )
    assert kb_resp.status_code == 200
    assert kb_resp.json()["found"] is True
    assert kb_resp.json()["hits"][0]["id"] == "KB-104"

    metrics_resp = test_client.get(
        "/api/metrics",
        headers={"Authorization": f"Bearer {agent_token}"},
    )
    assert metrics_resp.status_code == 200
    metrics = metrics_resp.json()
    assert metrics["total_requests"] >= 3
    assert metrics["total_ai_calls"] >= 3


def test_rate_limiting_login_and_ai_triage_returns_429(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "ratelimit_supportdesk.db"
    monkeypatch.setenv("DATABASE_PATH", str(db_file))
    monkeypatch.setenv("JWT_SECRET_KEY", "rate-limit-test-signing-secret-over-32-bytes")
    monkeypatch.setenv("OPENAI_API_KEY", "")
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("RATE_LIMIT_ENABLED", "true")
    monkeypatch.setenv("RATE_LIMIT_LOGIN", "2/minute")
    monkeypatch.setenv("RATE_LIMIT_AI_TRIAGE", "2/minute")

    reset_runtime_metrics()
    clear_kb_index_cache()
    init_db(str(db_file))
    app = create_app()

    with TestClient(app) as client:
        token = login_token(client, "ananya@demo.local")
        second_login = client.post(
            "/api/auth/login",
            json={"email": "ananya@demo.local", "password": "DemoPass#2026"},
        )
        assert second_login.status_code == 200

        blocked_login = client.post(
            "/api/auth/login",
            json={"email": "ananya@demo.local", "password": "DemoPass#2026"},
        )
        assert blocked_login.status_code == 429
        assert blocked_login.json()["title"] == "Rate Limit Exceeded"
        assert "retry-after" in {k.lower() for k in blocked_login.headers}

        headers = {"Authorization": f"Bearer {token}"}
        for _ in range(2):
            ok_triage = client.post(
                "/api/ai/triage",
                headers=headers,
                json={"title": "VPN drops often", "description": "AnyConnect disconnects on laptop."},
            )
            assert ok_triage.status_code == 200

        blocked_triage = client.post(
            "/api/ai/triage",
            headers=headers,
            json={"title": "VPN drops often", "description": "AnyConnect disconnects on laptop."},
        )
        assert blocked_triage.status_code == 429
        assert blocked_triage.json()["status"] == 429
