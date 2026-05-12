#!/usr/bin/env python3
"""
CI gate: chạy Phase A (MOCK hoặc REAL) và fail nếu metric < min_ok (Lab PDF A.4).

Usage:
  python scripts/run_eval.py
  python scripts/run_eval.py --real
  python scripts/run_eval.py --fast   # ít câu hơn cho smoke test
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--real", action="store_true", help="Gọi API thật (cần key)")
    parser.add_argument("--fast", action="store_true", help="Chỉ 20 câu Phase A")
    parser.add_argument("--questions", type=int, default=None)
    args = parser.parse_args()

    n_q = args.questions or (20 if args.fast else 50)
    mock = not args.real

    from config import RAGAS_THRESHOLDS
    from phase_a_ragas.run_phase_a import run as run_phase_a

    res = run_phase_a(n_questions=n_q, mock=mock)
    agg = res.get("aggregate", {})
    failed = []
    if mock:
        # CI / MOCK: chỉ fail nếu metric cực thấp (pipeline hỏng), không gate theo min_ok production.
        for m, v in agg.items():
            if v < 0.45:
                failed.append(f"{m}={v:.4f} < 0.45 (sanity)")
    else:
        for m, th in RAGAS_THRESHOLDS.items():
            v = agg.get(m, 0)
            if v < th["min_ok"]:
                failed.append(f"{m}={v:.4f} < min_ok {th['min_ok']}")

    if failed:
        print("EVAL GATE FAILED:")
        for line in failed:
            print(" ", line)
        return 1
    if mock:
        print("EVAL GATE OK — MOCK sanity check (all metrics ≥ 0.45). Use --real for min_ok gate.")
    else:
        print("EVAL GATE OK — all metrics ≥ min_ok thresholds.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
