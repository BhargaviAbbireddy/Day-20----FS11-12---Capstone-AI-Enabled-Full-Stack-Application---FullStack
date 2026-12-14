"""Structured JSON logging, OpenTelemetry spans, and latency/cost metrics."""

from __future__ import annotations

import json
import logging
import sqlite3
from collections import deque
from datetime import datetime, timezone
from threading import Lock
from typing import Deque

from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider

from .schemas import AITelemetryItem, MetricsSummary

# Configure OpenTelemetry tracer safely for local observability
_resource = Resource.create({"service.name": "supportdesk-ai-api"})
_provider = TracerProvider(resource=_resource)
if not isinstance(trace.get_tracer_provider(), TracerProvider):
    trace.set_tracer_provider(_provider)
tracer = trace.get_tracer("supportdesk.api")

# Structured JSON logger
logger = logging.getLogger("supportdesk.access")
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False

_metrics_lock = Lock()
_request_latencies_ms: Deque[float] = deque(maxlen=2000)
_total_requests = 0
_error_requests = 0


def reset_runtime_metrics() -> None:
    """Reset in-memory request metrics (useful for deterministic tests)."""
    global _total_requests, _error_requests
    with _metrics_lock:
        _request_latencies_ms.clear()
        _total_requests = 0
        _error_requests = 0


def record_request_metric(
    request_id: str,
    method: str,
    path: str,
    status_code: int,
    latency_ms: float,
) -> None:
    """Record per-request latency/errors and emit a structured JSON log line."""
    global _total_requests, _error_requests
    with _metrics_lock:
        _total_requests += 1
        if status_code >= 400:
            _error_requests += 1
        _request_latencies_ms.append(round(latency_ms, 2))

    payload = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "request_id": request_id,
        "method": method,
        "path": path,
        "status_code": status_code,
        "latency_ms": round(latency_ms, 2),
    }
    logger.info(json.dumps(payload))


def record_ai_telemetry(
    conn: sqlite3.Connection,
    endpoint: str,
    model_used: str,
    fallback_used: bool,
    latency_ms: float,
    input_tokens: int,
    output_tokens: int,
    estimated_cost_usd: float,
    masked_pii_count: int,
) -> None:
    """Persist AI invocation telemetry for cost, token, and fallback visibility."""
    now_iso = datetime.now(timezone.utc).isoformat()
    conn.execute(
        """
        INSERT INTO ai_telemetry (
            endpoint, model_used, fallback_used, latency_ms,
            input_tokens, output_tokens, estimated_cost_usd, masked_pii_count, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
        """,
        (
            endpoint,
            model_used,
            1 if fallback_used else 0,
            round(latency_ms, 2),
            input_tokens,
            output_tokens,
            round(estimated_cost_usd, 6),
            masked_pii_count,
            now_iso,
        ),
    )
    conn.commit()


def _percentile(sorted_vals: list[float], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    idx = int(round((pct / 100.0) * (len(sorted_vals) - 1)))
    return round(sorted_vals[max(0, min(idx, len(sorted_vals) - 1))], 2)


def get_metrics_summary(conn: sqlite3.Connection) -> MetricsSummary:
    """Aggregate API latency metrics and SQLite AI telemetry logs."""
    with _metrics_lock:
        latencies = sorted(_request_latencies_ms)
        total_req = _total_requests
        err_req = _error_requests

    rows = conn.execute(
        """
        SELECT id, endpoint, model_used, fallback_used, latency_ms,
               input_tokens, output_tokens, estimated_cost_usd, masked_pii_count, created_at
        FROM ai_telemetry
        ORDER BY id DESC;
        """
    ).fetchall()

    ai_latencies = sorted(float(r["latency_ms"]) for r in rows)
    total_ai = len(rows)
    fallback_calls = sum(1 for r in rows if int(r["fallback_used"]) == 1)
    total_in = sum(int(r["input_tokens"]) for r in rows)
    total_out = sum(int(r["output_tokens"]) for r in rows)
    total_cost = round(sum(float(r["estimated_cost_usd"]) for r in rows), 6)

    recent_logs = [
        AITelemetryItem(
            id=r["id"],
            endpoint=r["endpoint"],
            model_used=r["model_used"],
            fallback_used=bool(r["fallback_used"]),
            latency_ms=round(float(r["latency_ms"]), 2),
            input_tokens=int(r["input_tokens"]),
            output_tokens=int(r["output_tokens"]),
            estimated_cost_usd=round(float(r["estimated_cost_usd"]), 6),
            masked_pii_count=int(r["masked_pii_count"]),
            created_at=r["created_at"],
        )
        for r in rows[:15]
    ]

    return MetricsSummary(
        total_requests=total_req,
        error_requests=err_req,
        api_p50_ms=_percentile(latencies, 50),
        api_p95_ms=_percentile(latencies, 95),
        total_ai_calls=total_ai,
        fallback_calls=fallback_calls,
        fallback_rate_pct=round((fallback_calls / total_ai) * 100.0, 1) if total_ai else 0.0,
        total_input_tokens=total_in,
        total_output_tokens=total_out,
        total_estimated_cost_usd=total_cost,
        ai_p95_ms=_percentile(ai_latencies, 95),
        recent_ai_logs=recent_logs,
    )
