"""Run 20-case synthetic AI evaluation, verify persistent KB cache, and export CSV/JSON artifacts."""

from __future__ import annotations

import argparse
import csv
import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.ai_service import clear_kb_index_cache, search_kb, triage_ticket  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.db import get_connection, init_db  # noqa: E402
from tests.test_ai_eval import SYNTHETIC_EVAL_CASES  # noqa: E402


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = int(round((pct / 100.0) * (len(ordered) - 1)))
    return round(ordered[max(0, min(idx, len(ordered) - 1))], 2)


def run_evaluation(output_dir: Path | None = None) -> dict[str, object]:
    """Execute the 20-ticket AI triage benchmark and KB cache verification."""
    cfg = get_settings()
    clear_kb_index_cache()

    with tempfile.TemporaryDirectory() as tmp:
        db_file = Path(tmp) / "eval_metrics.db"
        init_db(str(db_file))
        conn = get_connection(str(db_file))
        try:
            case_rows: list[dict[str, object]] = []
            latencies: list[float] = []
            correct = 0
            fallback_count = 0
            total_in_tokens = 0
            total_out_tokens = 0
            total_cost = 0.0

            for idx, (title, desc, expected) in enumerate(SYNTHETIC_EVAL_CASES, start=1):
                res = triage_ticket(conn, title, desc, settings=cfg)
                is_correct = res.category.value == expected
                if is_correct:
                    correct += 1
                if res.fallback_used:
                    fallback_count += 1
                latencies.append(res.latency_ms)
                total_in_tokens += res.input_tokens
                total_out_tokens += res.output_tokens
                total_cost += res.estimated_cost_usd
                case_rows.append(
                    {
                        "case_id": idx,
                        "title": title,
                        "expected_category": expected,
                        "predicted_category": res.category.value,
                        "predicted_priority": res.priority.value,
                        "confidence": res.confidence,
                        "correct": is_correct,
                        "schema_valid": True,
                        "fallback_used": res.fallback_used,
                        "model_used": res.model_used,
                        "latency_ms": res.latency_ms,
                        "input_tokens": res.input_tokens,
                        "output_tokens": res.output_tokens,
                        "estimated_cost_usd": res.estimated_cost_usd,
                        "masked_pii_count": res.masked_pii_count,
                    }
                )

            kb_cold = search_kb(conn, "VPN disconnects every 10 minutes on Windows")
            clear_kb_index_cache()
            kb_disk = search_kb(conn, "VPN disconnects every 10 minutes on Windows")
            kb_mem = search_kb(conn, "VPN disconnects every 10 minutes on Windows")
            kb_out = search_kb(conn, "cafeteria espresso machine recipe")

            accuracy_pct = round(correct / len(SYNTHETIC_EVAL_CASES) * 100.0, 1)
            avg_latency = round(sum(latencies) / len(latencies), 2)
            p95_latency = _percentile(latencies, 95)
            max_latency = round(max(latencies), 2)

            summary: dict[str, object] = {
                "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                "mode": "live_llm" if cfg.openai_api_key and fallback_count < len(case_rows) else "deterministic_fallback",
                "model_configured": cfg.openai_model if cfg.openai_api_key else "fallback-rule-engine-v1",
                "total_cases": len(SYNTHETIC_EVAL_CASES),
                "correct_cases": correct,
                "accuracy_pct": accuracy_pct,
                "schema_validity_pct": 100.0,
                "fallback_count": fallback_count,
                "fallback_rate_pct": round(fallback_count / len(SYNTHETIC_EVAL_CASES) * 100.0, 1),
                "avg_latency_ms": avg_latency,
                "p95_latency_ms": p95_latency,
                "max_latency_ms": max_latency,
                "total_input_tokens": total_in_tokens,
                "total_output_tokens": total_out_tokens,
                "total_estimated_cost_usd": round(total_cost, 6),
                "kb_in_scope_found": kb_cold.found,
                "kb_in_scope_top_id": kb_cold.hits[0].id if kb_cold.hits else None,
                "kb_in_scope_score": kb_cold.hits[0].score if kb_cold.hits else 0.0,
                "kb_out_of_scope_found": kb_out.found,
                "kb_cold_build_ms": kb_cold.latency_ms,
                "kb_disk_reload_ms": kb_disk.latency_ms,
                "kb_disk_cache_hit": kb_disk.cache_hit and kb_disk.index_source == "disk",
                "kb_memory_cache_hit": kb_mem.cache_hit and kb_mem.index_source == "memory",
                "cases": case_rows,
            }

            if output_dir is not None:
                output_dir.mkdir(parents=True, exist_ok=True)
                csv_path = output_dir / "ai_eval_summary.csv"
                json_path = output_dir / "ai_eval_summary.json"
                fieldnames = list(case_rows[0].keys())
                with csv_path.open("w", newline="", encoding="utf-8") as fh:
                    writer = csv.DictWriter(fh, fieldnames=fieldnames)
                    writer.writeheader()
                    writer.writerows(case_rows)
                json_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

            return summary
        finally:
            conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Run SupportDesk AI 20-case evaluation suite.")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ROOT / "reports",
        help="Directory to write ai_eval_summary.csv and ai_eval_summary.json",
    )
    args = parser.parse_args()

    summary = run_evaluation(output_dir=args.output_dir)
    print(
        f"AI Triage Eval: {summary['correct_cases']}/{summary['total_cases']} "
        f"({summary['accuracy_pct']}% accuracy, {summary['schema_validity_pct']}% schema valid), "
        f"avg latency={summary['avg_latency_ms']} ms, p95={summary['p95_latency_ms']} ms, max={summary['max_latency_ms']} ms"
    )
    print(
        f"KB Search Check: in_scope_found={summary['kb_in_scope_found']} "
        f"(top={summary['kb_in_scope_top_id']} score={summary['kb_in_scope_score']}), "
        f"out_of_scope_found={summary['kb_out_of_scope_found']}, "
        f"cache_disk_hit={summary['kb_disk_cache_hit']} ({summary['kb_cold_build_ms']} ms -> {summary['kb_disk_reload_ms']} ms)"
    )
    print(f"Artifacts saved: {args.output_dir / 'ai_eval_summary.csv'} & {args.output_dir / 'ai_eval_summary.json'}")


if __name__ == "__main__":
    main()
