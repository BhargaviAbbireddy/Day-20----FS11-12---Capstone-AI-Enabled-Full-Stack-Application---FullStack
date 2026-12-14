"""Run 20-case synthetic AI evaluation and print measured accuracy & latency."""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.ai_service import search_kb, triage_ticket  # noqa: E402
from app.db import get_connection, init_db  # noqa: E402
from tests.test_ai_eval import SYNTHETIC_EVAL_CASES  # noqa: E402


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        db_file = Path(tmp) / "eval_metrics.db"
        init_db(str(db_file))
        conn = get_connection(str(db_file))
        try:
            correct = 0
            latencies: list[float] = []
            for title, desc, expected in SYNTHETIC_EVAL_CASES:
                res = triage_ticket(conn, title, desc)
                latencies.append(res.latency_ms)
                if res.category.value == expected:
                    correct += 1

            kb_in = search_kb(conn, "VPN disconnects every 10 minutes on Windows")
            kb_out = search_kb(conn, "cafeteria espresso machine recipe")

            print(
                f"AI Triage Eval: {correct}/{len(SYNTHETIC_EVAL_CASES)} "
                f"({correct / len(SYNTHETIC_EVAL_CASES) * 100:.1f}% accuracy), "
                f"avg latency={sum(latencies)/len(latencies):.2f} ms, "
                f"max latency={max(latencies):.2f} ms"
            )
            print(
                f"KB Search Check: in_scope_found={kb_in.found} (top={kb_in.hits[0].id} score={kb_in.hits[0].score}), "
                f"out_of_scope_found={kb_out.found}"
            )
        finally:
            conn.close()


if __name__ == "__main__":
    main()
