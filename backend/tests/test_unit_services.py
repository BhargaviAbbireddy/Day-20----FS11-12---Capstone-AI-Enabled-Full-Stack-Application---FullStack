"""Unit tests for security, SLA calculation, PII masking, and AI fallback."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

import pytest

from app.ai_service import clear_kb_index_cache, mask_pii, search_kb, triage_ticket
from app.config import Settings, validate_runtime_security
from app.db import get_connection, init_db
from app.schemas import Role, TicketPriority, UserPublic
from app.security import create_access_token, decode_access_token, hash_password, verify_password
from app.ticket_service import SLA_HOURS, compute_sla_due


def test_password_hash_and_verify():
    pw = "StrongTest#99"
    hashed = hash_password(pw)
    assert hashed != pw
    assert hashed.startswith("$2")
    assert verify_password(pw, hashed) is True
    assert verify_password("wrong", hashed) is False


def test_jwt_roundtrip():
    user = UserPublic(
        id=42,
        name="Test User",
        email="tester@demo.local",
        role=Role.AGENT,
        created_at="2026-12-14T00:00:00Z",
    )
    settings = Settings(
        app_env="test",
        jwt_secret_key="unit-test-secret-with-at-least-32-bytes-length",
        jwt_algorithm="HS256",
        access_token_expire_minutes=30,
        database_path=":memory:",
        cors_origins=["*"],
        openai_api_key="",
        openai_model="gpt-4o-mini",
        llm_timeout_seconds=5.0,
    )
    token = create_access_token(user, settings=settings)
    decoded = decode_access_token(token, settings=settings)
    assert decoded.id == 42
    assert decoded.role == Role.AGENT
    assert decoded.email == "tester@demo.local"


def test_compute_sla_due_windows():
    base = datetime(2026, 12, 14, 10, 0, 0, tzinfo=timezone.utc)
    for priority, expected_hours in SLA_HOURS.items():
        due_dt = datetime.fromisoformat(compute_sla_due(priority, base))
        diff_hours = (due_dt - base).total_seconds() / 3600.0
        assert diff_hours == expected_hours


def test_pii_masking_redacts_email_phone_and_id():
    raw = "Contact jane.doe@company.com or call 415-555-0199, ID 123-45-6789."
    masked, count = mask_pii(raw)
    assert "jane.doe@company.com" not in masked
    assert "415-555-0199" not in masked
    assert "123-45-6789" not in masked
    assert "[EMAIL_REDACTED]" in masked
    assert "[PHONE_REDACTED]" in masked
    assert "[ID_REDACTED]" in masked
    assert count == 3


def test_ai_triage_falls_back_gracefully_on_llm_error(tmp_path: Path):
    db_file = tmp_path / "unit.db"
    init_db(str(db_file))
    conn = get_connection(str(db_file))
    try:
        cfg = Settings(
            app_env="test",
            jwt_secret_key="unit-secret",
            jwt_algorithm="HS256",
            access_token_expire_minutes=30,
            database_path=str(db_file),
            cors_origins=["*"],
            openai_api_key="sk-mocked-key-for-error-test",
            openai_model="gpt-4o-mini",
            llm_timeout_seconds=2.0,
        )
        with patch("app.ai_service._call_openai_triage", side_effect=TimeoutError("429 / timeout")):
            res = triage_ticket(
                conn,
                "VPN keeps disconnecting",
                "Cannot connect to corporate VPN gateway on laptop; reach me at user@demo.local",
                settings=cfg,
            )
        assert res.fallback_used is True
        assert res.model_used == "fallback-rule-engine-v1"
        assert res.category.value == "network"
        assert res.masked_pii_count == 1
        assert "[EMAIL_REDACTED]" in res.masked_preview
    finally:
        conn.close()


def test_ai_triage_uses_mocked_llm_when_valid(tmp_path: Path):
    db_file = tmp_path / "unit_llm.db"
    init_db(str(db_file))
    conn = get_connection(str(db_file))
    try:
        cfg = Settings(
            app_env="test",
            jwt_secret_key="unit-secret",
            jwt_algorithm="HS256",
            access_token_expire_minutes=30,
            database_path=str(db_file),
            cors_origins=["*"],
            openai_api_key="sk-mocked-valid",
            openai_model="gpt-4o-mini",
            llm_timeout_seconds=2.0,
        )
        mock_payload = (
            {
                "category": "access",
                "priority": "critical",
                "confidence": 0.96,
                "reasoning": "User locked out of Okta SSO MFA.",
                "suggested_reply": "We have initiated an MFA reset for your account.",
            },
            95,
            42,
        )
        with patch("app.ai_service._call_openai_triage", return_value=mock_payload):
            res = triage_ticket(conn, "MFA lockout", "Locked out of Okta SSO", settings=cfg)
        assert res.fallback_used is False
        assert res.model_used == "gpt-4o-mini"
        assert res.category.value == "access"
        assert res.priority == TicketPriority.CRITICAL
        assert res.input_tokens == 95
        assert res.output_tokens == 42
        assert res.estimated_cost_usd > 0
    finally:
        conn.close()


def test_kb_search_handles_in_scope_and_out_of_scope(tmp_path: Path):
    db_file = tmp_path / "unit_kb.db"
    init_db(str(db_file))
    conn = get_connection(str(db_file))
    try:
        in_scope = search_kb(conn, "VPN disconnects every 10 minutes on Windows")
        assert in_scope.found is True
        assert len(in_scope.hits) >= 1
        assert in_scope.hits[0].id == "KB-101"

        out_of_scope = search_kb(conn, "cafeteria espresso machine recipe for cappuccino")
        assert out_of_scope.found is False
        assert out_of_scope.hits == []
    finally:
        conn.close()


def test_kb_persistent_cache_reload_and_invalidation(tmp_path: Path):
    db_file = tmp_path / "unit_kb_cache.db"
    init_db(str(db_file))
    conn = get_connection(str(db_file))
    try:
        clear_kb_index_cache()
        first = search_kb(conn, "VPN disconnects every 10 minutes on Windows")
        assert first.found is True
        assert first.cache_hit is False
        assert first.index_source == "rebuilt"
        cache_file = tmp_path / "kb_index_cache.json"
        assert cache_file.is_file()

        second = search_kb(conn, "VPN disconnects every 10 minutes on Windows")
        assert second.cache_hit is True
        assert second.index_source == "memory"
        assert second.hits[0].score == first.hits[0].score

        clear_kb_index_cache()
        reloaded = search_kb(conn, "VPN disconnects every 10 minutes on Windows")
        assert reloaded.cache_hit is True
        assert reloaded.index_source == "disk"
        assert reloaded.hits[0].id == first.hits[0].id
        assert reloaded.hits[0].score == first.hits[0].score

        now_iso = datetime.now(timezone.utc).isoformat()
        conn.execute(
            """
            INSERT INTO tickets (
                title, description, category, priority, status, sla_due_at,
                created_by, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                "Zscaler proxy cert renewal guide",
                "Import corporate Zscaler root certificate bundle into Python certifi store.",
                "network",
                "low",
                "resolved",
                now_iso,
                1,
                now_iso,
                now_iso,
            ),
        )
        conn.commit()

        after_insert = search_kb(conn, "Zscaler proxy cert renewal guide")
        assert after_insert.cache_hit is False
        assert after_insert.index_source == "rebuilt"
        assert after_insert.found is True
        assert any(hit.source_type == "resolved_ticket" for hit in after_insert.hits)
    finally:
        conn.close()


def test_production_secret_guard_rejects_default_and_short_keys():
    insecure = Settings(
        app_env="production",
        jwt_secret_key="dev-only-local-capstone-signing-key-change-in-prod",
        jwt_algorithm="HS256",
        access_token_expire_minutes=30,
        database_path=":memory:",
        cors_origins=["http://localhost:3000"],
        openai_api_key="",
        openai_model="gpt-4o-mini",
        llm_timeout_seconds=5.0,
    )
    with pytest.raises(RuntimeError, match="JWT_SECRET_KEY"):
        validate_runtime_security(insecure)

    too_short = Settings(
        app_env="production",
        jwt_secret_key="too-short-secret",
        jwt_algorithm="HS256",
        access_token_expire_minutes=30,
        database_path=":memory:",
        cors_origins=["http://localhost:3000"],
        openai_api_key="",
        openai_model="gpt-4o-mini",
        llm_timeout_seconds=5.0,
    )
    with pytest.raises(RuntimeError, match="JWT_SECRET_KEY"):
        validate_runtime_security(too_short)

    valid = Settings(
        app_env="production",
        jwt_secret_key="prod-only-strong-random-signing-secret-over-32-bytes",
        jwt_algorithm="HS256",
        access_token_expire_minutes=30,
        database_path=":memory:",
        cors_origins=["http://localhost:3000"],
        openai_api_key="",
        openai_model="gpt-4o-mini",
        llm_timeout_seconds=5.0,
    )
    validate_runtime_security(valid)
