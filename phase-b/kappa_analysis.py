#!/usr/bin/env python3
"""
Cohen's kappa analysis (Lab PDF B.3) — đọc phase-b_results.json và in diễn giải.

Chạy từ thư mục gốc repo:
  python phase-b/kappa_analysis.py
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    p = ROOT / "results" / "phase_b_results.json"
    if not p.exists():
        print("Chưa có results/phase_b_results.json — chạy `python run_all.py --phase b` trước.")
        return
    data = json.loads(p.read_text(encoding="utf-8"))
    kp = data.get("kappa_pairwise", {})
    ka = data.get("kappa_absolute", {})
    print("=== Cohen's Kappa (pairwise vs human subset) ===")
    print(f"  κ = {kp.get('kappa')}  (n={kp.get('n')})")
    print(f"  → {kp.get('interpretation')}")
    print(f"  Agreement: {kp.get('agreement_rate', 0):.1%}")
    print("=== Cohen's Kappa (absolute, discretized) ===")
    print(f"  κ = {ka.get('kappa')}  (n={ka.get('n')})")
    print(f"  → {ka.get('interpretation')}")
    print(f"  Agreement: {ka.get('agreement_rate', 0):.1%}")
    if kp.get("kappa", 1) < 0.6:
        print("\nNote: κ < 0.6 — xem phase-b/judge_bias_report.md (root cause section).")


if __name__ == "__main__":
    main()
