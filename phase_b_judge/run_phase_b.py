"""
phase_b_judge/run_phase_b.py
Runner cho Phase B: LLM-as-Judge pipeline
  - Pairwise comparison (A vs B)
  - Swap-and-average (position bias mitigation)
  - Cohen's κ calibration vs human labels
  - Bias summary report
"""
import json
import os
import sys
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).parent.parent))

from phase_b_judge.llm_judge import batch_judge_pairwise, batch_judge_absolute
from phase_b_judge.swap_average import batch_swap_average, compute_win_rates
from phase_b_judge.cohen_kappa import (
    compute_pairwise_kappa,
    compute_absolute_kappa,
    summarize_judge_biases,
)
from config import MOCK_MODE, DATA_DIR, RESULTS_DIR


def run(mock: bool = MOCK_MODE) -> dict:
    """
    Chạy toàn bộ Phase B.

    Steps:
      1. Load human_labels.json (10 items)
      2. Pairwise judge (A vs B) — raw verdict
      3. Swap-and-average — mitigate position bias
      4. Absolute scoring (1-5 rubric)
      5. Cohen κ calibration vs human
      6. Bias summary
      7. Save results

    Returns:
        dict với keys: pairwise, absolute, swap, kappa_pairwise,
                       kappa_absolute, win_rates, bias_report
    """
    print("\n" + "═" * 60)
    print("  PHASE B: LLM-AS-JUDGE EVALUATION")
    print("═" * 60)

    # ── Step 1: Load judge items (30 pairwise; 10 có human cho κ) ──
    labels_path = Path(DATA_DIR) / "judge_pairwise_items.json"
    if not labels_path.exists():
        labels_path = Path(DATA_DIR) / "human_labels.json"
    with open(labels_path, encoding="utf-8") as f:
        items = json.load(f)
    print(f"[Step 1] Loaded {len(items)} pairwise judge items from {labels_path.name}")

    # Prepare items for judge calls
    judge_items = [
        {
            "id":       item["id"],
            "question": item["question"],
            "answer_a": item["answer_a"],
            "answer_b": item["answer_b"],
            # carry human labels for calibration
            "human_pairwise":   item.get("human_pairwise", "tie"),
            "human_absolute_a": item.get("human_absolute_a", 3),
        }
        for item in items
    ]

    # ── Step 2: Pairwise judge ──
    print("\n[Step 2] Running pairwise judge (raw)...")
    pairwise_results = batch_judge_pairwise(judge_items, mock=mock)
    win_rates = compute_win_rates(pairwise_results)
    print(f"         A wins={win_rates['A_wins']}  "
          f"B wins={win_rates['B_wins']}  "
          f"ties={win_rates['ties']}")

    # ── Step 3: Swap-and-average ──
    print("\n[Step 3] Running swap-and-average (position bias mitigation)...")
    swap_results = batch_swap_average(judge_items, mock=mock)
    swap_win_rates = compute_win_rates(swap_results)
    print(f"         After swap → A={swap_win_rates['A_rate']:.1%}  "
          f"B={swap_win_rates['B_rate']:.1%}  "
          f"tie={swap_win_rates['tie_rate']:.1%}")

    # ── Step 4: Absolute scoring ──
    print("\n[Step 4] Running absolute scoring (1-5 rubric)...")
    abs_items = [
        {"id": it["id"], "question": it["question"],
         "answer": it["answer_a"], "context": ""}
        for it in judge_items
    ]
    absolute_results = batch_judge_absolute(abs_items, mock=mock)
    scores = [r["judge_score"] for r in absolute_results]
    mean_score = mean(scores) if scores else 0
    print(f"         Mean judge score: {mean_score:.2f} / 5.0")
    print(f"         Distribution: {_score_distribution(scores)}")

    # ── Step 5: Cohen κ calibration ──
    print("\n[Step 5] Computing Cohen's κ vs human labels...")

    # κ calibration: human vs final verdict sau swap-and-average (PDF)
    merged_pairwise = _merge_verdict(judge_items, swap_results, "swap_final")
    for row in merged_pairwise:
        row["judge_verdict"] = row.get("swap_final")
    kappa_pairwise  = compute_pairwise_kappa(merged_pairwise)

    merged_absolute = _merge_verdict(judge_items, absolute_results, "judge_score")
    kappa_absolute  = compute_absolute_kappa(merged_absolute)

    print(f"         Pairwise κ : {kappa_pairwise['kappa']:.4f} — {kappa_pairwise['interpretation']}")
    print(f"         Absolute κ : {kappa_absolute['kappa']:.4f} — {kappa_absolute['interpretation']}")
    print(f"         Agreement  : pairwise={kappa_pairwise['agreement_rate']:.1%}  "
          f"absolute={kappa_absolute['agreement_rate']:.1%}")

    # ── Step 6: Bias summary ──
    print("\n[Step 6] Generating bias analysis report...")
    bias_report = summarize_judge_biases(swap_results, merged_absolute)
    print(bias_report)

    # ── Step 7: Save ──
    os.makedirs(RESULTS_DIR, exist_ok=True)

    results = {
        "mock_mode":      mock,
        "n_items":        len(items),
        "pairwise":       win_rates,
        "swap":           swap_win_rates,
        "absolute": {
            "mean_score":  round(mean_score, 3),
            "scores":      scores,
            "distribution": _score_distribution(scores),
        },
        "kappa_pairwise": kappa_pairwise,
        "kappa_absolute": kappa_absolute,
        "bias_report":    bias_report,
        "raw_pairwise":   pairwise_results,
        "raw_swap":       swap_results,
        "raw_absolute":   absolute_results,
    }

    result_path = Path(RESULTS_DIR) / "phase_b_results.json"
    with open(result_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2, default=str)

    report_path = Path(RESULTS_DIR) / "phase_b_report.txt"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(_format_report(results))

    print(f"\n[Phase B] Results saved → {result_path}")

    root_cause = ""
    if kappa_pairwise.get("kappa", 1) < 0.6 and kappa_pairwise.get("n", 0) > 0:
        root_cause = (
            "## Root cause analysis (κ < 0.6)\n\n"
            "- Đối chiếu `human_winner` trong `phase-b/human_labels.csv` với cột `answer_a`/`answer_b` (đúng chiều).\n"
            "- Mock judge có nhiễu ngẫu nhiên nhẹ; với κ thấp, chạy lại `python run_all.py --phase b --real`.\n"
            "- Xem length/position metrics trong `judge_bias_report.md`; cân nhắc rubric chi tiết hơn.\n"
        )
    try:
        from scripts import lab_deliverables as _ld

        _ld.export_phase_b_deliverables(
            swap_results,
            absolute_results,
            judge_items,
            bias_report,
            kappa_pairwise,
            root_cause_md=root_cause,
        )
        print("[Phase B] PDF deliverables → phase-b/ (pairwise_results.csv, …)")
    except Exception as exc:
        print(f"[Phase B] Deliverable export skipped: {exc}")

    return results


# ─────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────

def _merge_verdict(base_items: list, judged_items: list, verdict_key: str) -> list:
    """Merge judge verdict back onto base items (carry human labels)."""
    id_map = {r["id"]: r for r in judged_items}
    merged = []
    for item in base_items:
        row = dict(item)
        if item["id"] in id_map:
            row[verdict_key] = id_map[item["id"]].get(verdict_key)
        merged.append(row)
    return merged


def _score_distribution(scores: list) -> str:
    from collections import Counter
    cnt = Counter(scores)
    return " ".join(f"{k}★×{v}" for k, v in sorted(cnt.items()))


def _format_report(results: dict) -> str:
    lines = [
        "=" * 60,
        "PHASE B: LLM-AS-JUDGE REPORT",
        "=" * 60,
        "",
        f"Items evaluated : {results['n_items']}",
        f"Mock mode       : {results['mock_mode']}",
        "",
        "─── PAIRWISE RESULTS (raw) ───",
        f"  A wins : {results['pairwise']['A_wins']}  ({results['pairwise']['A_rate']:.1%})",
        f"  B wins : {results['pairwise']['B_wins']}  ({results['pairwise']['B_rate']:.1%})",
        f"  Ties   : {results['pairwise']['ties']}  ({results['pairwise']['tie_rate']:.1%})",
        "",
        "─── AFTER SWAP-AND-AVERAGE ───",
        f"  A wins : {results['swap']['A_wins']}  ({results['swap']['A_rate']:.1%})",
        f"  B wins : {results['swap']['B_wins']}  ({results['swap']['B_rate']:.1%})",
        f"  Ties   : {results['swap']['ties']}  ({results['swap']['tie_rate']:.1%})",
        "",
        "─── ABSOLUTE SCORING (1-5) ───",
        f"  Mean score  : {results['absolute']['mean_score']:.2f} / 5.0",
        f"  Distribution: {results['absolute']['distribution']}",
        "",
        "─── COHEN'S KAPPA CALIBRATION ───",
        f"  Pairwise κ : {results['kappa_pairwise']['kappa']:.4f}",
        f"             : {results['kappa_pairwise']['interpretation']}",
        f"  Agreement  : {results['kappa_pairwise']['agreement_rate']:.1%}",
        "",
        f"  Absolute κ : {results['kappa_absolute']['kappa']:.4f}",
        f"             : {results['kappa_absolute']['interpretation']}",
        f"  Agreement  : {results['kappa_absolute']['agreement_rate']:.1%}",
        "",
        "─── BIAS ANALYSIS ───",
        results["bias_report"],
        "=" * 60,
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    run()
