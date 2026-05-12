"""
phase_a_ragas/run_phase_a.py
Runner cho Phase A: Build test set + RAGAS evaluation + Failure analysis
"""
import json
import os
import sys
from pathlib import Path

# Ensure project root on path
sys.path.insert(0, str(Path(__file__).parent.parent))

from phase_a_ragas.test_set_builder import build_test_set
from phase_a_ragas.ragas_runner import run_ragas, check_thresholds
from phase_a_ragas.failure_analyzer import generate_failure_report, generate_failure_analysis_markdown
from config import MOCK_MODE, DATA_DIR, RESULTS_DIR


def run(n_questions: int = 50, mock: bool = MOCK_MODE) -> dict:
    """
    Chạy toàn bộ Phase A.

    Steps:
      1. Load domain documents
      2. Build test set (3 distributions: simple/reasoning/multi_context)
      3. Run RAGAS 4 metrics
      4. Failure cluster analysis
      5. Save results

    Returns:
        dict với keys: test_set, ragas_result, threshold_status, report
    """
    print("\n" + "═" * 60)
    print("  PHASE A: RAGAS EVALUATION")
    print("═" * 60)

    # ── Step 1: Load docs ──
    docs_path = Path(DATA_DIR) / "sample_docs.json"
    with open(docs_path, encoding="utf-8") as f:
        docs = json.load(f)
    print(f"[Step 1] Loaded {len(docs)} domain documents")

    # ── Step 2: Build test set ──
    test_set = build_test_set(docs, n=n_questions, mock=mock)
    print(f"[Step 2] Built test set: {len(test_set)} questions")
    _show_distribution(test_set)

    # Save test set
    os.makedirs(RESULTS_DIR, exist_ok=True)
    ts_path = Path(RESULTS_DIR) / "test_set.json"
    with open(ts_path, "w", encoding="utf-8") as f:
        json.dump(test_set, f, ensure_ascii=False, indent=2)
    print(f"[Step 2] Test set saved → {ts_path}")

    # ── Step 3: Run RAGAS ──
    ragas_result = run_ragas(test_set, mock=mock)
    print(f"\n[Step 3] RAGAS done in {ragas_result['elapsed_sec']}s")
    print("[Step 3] Aggregate scores:")
    for m, v in ragas_result["aggregate"].items():
        print(f"         {m:<25} {v:.4f}")

    # ── Step 4: Check thresholds ──
    threshold_status = check_thresholds(ragas_result["aggregate"])
    all_pass = all(s == "PASS" for s in threshold_status.values())
    print(f"\n[Step 4] Threshold check: {'✅ ALL PASS' if all_pass else '⚠️  Some metrics below target'}")
    for m, s in threshold_status.items():
        icon = {"PASS": "✅", "WARN": "⚠️ ", "FAIL": "❌"}.get(s, "?")
        print(f"         {icon} {m:<25} {s}")

    # ── Step 5: Failure analysis ──
    report = generate_failure_report(
        ragas_result["per_question"],
        ragas_result["aggregate"],
        threshold_status,
    )
    failure_md = generate_failure_analysis_markdown(
        ragas_result["per_question"],
        ragas_result["aggregate"],
        threshold_status,
    )
    print("\n" + report)

    # Save results
    results = {
        "test_set_size":    len(test_set),
        "mock_mode":        mock,
        "aggregate":        ragas_result["aggregate"],
        "threshold_status": threshold_status,
        "all_pass":         all_pass,
        "elapsed_sec":      ragas_result["elapsed_sec"],
        "per_question":     ragas_result["per_question"],
    }
    result_path = Path(RESULTS_DIR) / "phase_a_results.json"
    with open(result_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    report_path = Path(RESULTS_DIR) / "phase_a_report.txt"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report)

    print(f"\n[Phase A] Results saved → {result_path}")

    try:
        from scripts import lab_deliverables as _ld

        _ld.export_phase_a_deliverables(test_set, results, report, failure_md)
        print("[Phase A] PDF deliverables → phase-a/ (testset_v1.csv, ragas_*, failure_analysis.md, …)")
    except Exception as exc:
        print(f"[Phase A] Deliverable export skipped: {exc}")

    return results


def _show_distribution(test_set: list) -> None:
    from collections import Counter
    counts = Counter(q["question_type"] for q in test_set)
    total  = len(test_set)
    print(f"          Distribution: ", end="")
    for qtype, n in counts.items():
        print(f"{qtype}={n}({n/total:.0%}) ", end="")
    print()


if __name__ == "__main__":
    run()
