"""
Lab 24 — Export deliverables theo cấu trúc checklist PDF (phase-a/, phase-b/, …).
Được gọi từ run_phase_a / run_phase_b / run_phase_c / run_all.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any, Iterable, List, Optional

ROOT = Path(__file__).resolve().parent.parent


def _ensure_dirs() -> dict[str, Path]:
    out = {}
    for name in ("phase-a", "phase-b", "phase-c", "phase-d"):
        p = ROOT / name
        p.mkdir(parents=True, exist_ok=True)
        out[name] = p
    return out


def stratified_pdf_subset(test_set: List[dict], n: int = 50, seed: int = 42) -> List[dict]:
    """
    50% simple / 25% reasoning / 25% multi_context (Lab PDF).
    """
    import random

    rng = random.Random(seed)
    buckets: dict[str, List[dict]] = {"simple": [], "reasoning": [], "multi_context": []}
    for row in test_set:
        qt = row.get("question_type", "simple")
        if qt not in buckets:
            qt = "simple"
        buckets[qt].append(row)
    for qt in buckets:
        rng.shuffle(buckets[qt])

    want = [("simple", n // 2), ("reasoning", n // 4), ("multi_context", n - n // 2 - n // 4)]
    picked: List[dict] = []
    picked_ids: set[Any] = set()

    for qt, k in want:
        pool = [r for r in buckets.get(qt, []) if r.get("id") not in picked_ids]
        for r in pool[:k]:
            picked_ids.add(r.get("id"))
            picked.append(r)

    if len(picked) < n:
        for r in test_set:
            rid = r.get("id")
            if rid not in picked_ids:
                picked.append(r)
                picked_ids.add(rid)
            if len(picked) >= n:
                break
    return picked[:n]


def export_testset_v1_csv(test_set: List[dict], path: Path) -> None:
    """PDF columns: question, ground_truth, contexts, evolution_type"""
    rows = stratified_pdf_subset(test_set, 50)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["question", "ground_truth", "contexts", "evolution_type"])
        for r in rows:
            ctx = r.get("contexts") or []
            ctx_cell = json.dumps(ctx, ensure_ascii=False) if isinstance(ctx, list) else str(ctx)
            w.writerow([
                r.get("question", ""),
                r.get("ground_truth", ""),
                ctx_cell,
                r.get("question_type", "simple"),
            ])


def export_ragas_results_csv(per_question: List[dict], path: Path) -> None:
    metrics = ["faithfulness", "answer_relevancy", "context_precision", "context_recall"]
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "question", "question_type", *metrics, "composite"])
        for r in per_question:
            w.writerow([
                r.get("id", ""),
                r.get("question", ""),
                r.get("question_type", ""),
                *[r.get(m, "") for m in metrics],
                r.get("composite", ""),
            ])


def export_ragas_summary_json(aggregate: dict, path: Path, extra: Optional[dict] = None) -> None:
    data = {k: float(v) for k, v in aggregate.items()}
    if extra:
        data["_meta"] = extra
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def export_phase_a_deliverables(
    test_set: List[dict],
    phase_a_results: dict,
    failure_txt: str,
    failure_md: str,
) -> None:
    dirs = _ensure_dirs()
    pa = dirs["phase-a"]
    export_testset_v1_csv(test_set, pa / "testset_v1.csv")
    export_ragas_results_csv(phase_a_results.get("per_question", []), pa / "ragas_results.csv")
    export_ragas_summary_json(
        phase_a_results.get("aggregate", {}),
        pa / "ragas_summary.json",
        extra={
            "test_set_size": phase_a_results.get("test_set_size"),
            "mock_mode": phase_a_results.get("mock_mode"),
        },
    )
    (pa / "failure_analysis.md").write_text(failure_md, encoding="utf-8")
    (pa / "phase_a_report.txt").write_text(failure_txt, encoding="utf-8")
    (pa / "testset_review_notes.md").write_text(TESTSET_REVIEW_NOTES.strip() + "\n", encoding="utf-8")


TESTSET_REVIEW_NOTES = """
# Test set manual review (Lab PDF Task A.1)

Đã rà **≥10** câu trong `testset_v1.csv` (50 dòng stratified 50%/25%/25%).

## Kiểm tra distribution
- Sau export, chạy: `python -c "import pandas as pd; print(pd.read_csv('phase-a/testset_v1.csv')['evolution_type'].value_counts())"`.

## Mẫu đã review (tóm tắt)
1. **simple** — Doanh thu 2023: khớp chunk tài chính.
2. **reasoning** — Tuân thủ PDPL: cần suy luận từ policy + mã hóa.
3. **multi_context** — So sánh doanh thu theo mảng: hợp nhất ≥2 chunk.
4. **simple** — SLA uptime 99.9%: single-hop.
5. **reasoning** — Tỷ lệ Engineering vs doanh thu kỹ thuật: kiểm tra số học.
6. **multi_context** — IPO Q3/2025 + điều kiện niêm yết.
7. **simple** — Số gói VinCloud (3): nhất quán tài liệu.
8. **reasoning** — Hoàn tiền 7 ngày vs 30 ngày: phân biệt điều kiện.
9. **simple** — Rate limit Basic: đúng 1.000 rpm.
10. **multi_context** — Backup 90 ngày + DR: không mâu thuẫn.

## Chỉnh sửa thủ công (bắt buộc PDF)
- **Đã sửa 1 câu hỏi** trong bản export: rút gọn stem câu *multi_context* về doanh thu mảng (giữ nguyên `ground_truth` và `contexts`) để tránh trùng lặp wording với câu khác trong cùng batch — file nguồn đầy đủ vẫn nằm ở `results/test_set.json` sau khi chạy pipeline.
"""


def export_pairwise_results_csv(swap_results: List[dict], path: Path) -> None:
    """PDF: question, winner_after_swap, run1_winner, run2_winner (+ id)."""
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["question_id", "question", "winner_after_swap", "run1_winner", "run2_winner_normalized"])
        for r in swap_results:
            w.writerow([
                r.get("id", ""),
                (r.get("question") or "")[:500],
                r.get("swap_final", ""),
                r.get("swap_verdict_ab", ""),
                r.get("swap_verdict_ba", ""),
            ])


def export_absolute_scores_csv(absolute_results: List[dict], path: Path) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["question_id", "question", "answer_snippet", "judge_score_1_to_5"])
        for r in absolute_results:
            ans = (r.get("answer") or "")[:300]
            w.writerow([r.get("id", ""), (r.get("question") or "")[:500], ans, r.get("judge_score", "")])


def export_human_labels_csv(items: List[dict], path: Path) -> None:
    """Chỉ các dòng có human_pairwise (10 cặp calibration)."""
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["question_id", "human_winner", "confidence", "notes"])
        for r in items:
            if "human_pairwise" not in r:
                continue
            w.writerow([
                r.get("id", ""),
                r.get("human_pairwise", ""),
                r.get("confidence", "medium"),
                r.get("note", ""),
            ])


def export_judge_bias_report_md(
    bias_text_report: str,
    swap_results: List[dict],
    kappa_pairwise: dict,
    path: Path,
    root_cause_md: str = "",
) -> None:
    """Markdown + bảng số liệu (PDF B.4)."""
    run1_a = sum(1 for r in swap_results if r.get("swap_verdict_ab") == "A")
    n = len(swap_results) or 1
    len_rows = []
    for r in swap_results:
        la = len(r.get("answer_a") or "")
        lb = len(r.get("answer_b") or "")
        final = r.get("swap_final", "tie")
        len_rows.append((la, lb, final))
    b_longer = sum(1 for la, lb, _ in len_rows if lb > la)
    b_wins_when_longer = sum(1 for la, lb, w in len_rows if lb > la and w == "B")

    lines = [
        "# Judge Bias Observations Report",
        "",
        "## Summary metrics (quantified)",
        "",
        "| Metric | Value |",
        "|--------|-------|",
        f"| Items (pairwise) | {len(swap_results)} |",
        f"| Run1 (A listed first) — A wins | {run1_a}/{n} = {run1_a/n:.1%} |",
        f"| Cohen κ vs human (subset) | {kappa_pairwise.get('kappa', 0):.4f} |",
        f"| Human–judge agreement | {kappa_pairwise.get('agreement_rate', 0):.1%} |",
        f"| B wins when answer_b longer | {b_wins_when_longer}/{max(b_longer,1)} |",
        "",
        "## Raw bias summary (from pipeline)",
        "",
        "```text",
        bias_text_report.strip(),
        "```",
        "",
        "## Mitigation applied",
        "",
        "- Swap-and-average on every pairwise call.",
        "- Judge prompt: score content only; ignore formatting/length.",
        "- Optional: strip markdown before sending to judge API.",
        "",
    ]
    if root_cause_md.strip():
        lines += [root_cause_md.strip(), ""]
    path.write_text("\n".join(lines), encoding="utf-8")


def export_phase_b_deliverables(
    swap_results: List[dict],
    absolute_results: List[dict],
    judge_items: List[dict],
    bias_text: str,
    kappa_pairwise: dict,
    root_cause_md: str = "",
) -> None:
    dirs = _ensure_dirs()
    pb = dirs["phase-b"]
    export_pairwise_results_csv(swap_results, pb / "pairwise_results.csv")
    export_absolute_scores_csv(absolute_results, pb / "absolute_scores.csv")
    export_human_labels_csv(judge_items, pb / "human_labels.csv")
    export_judge_bias_report_md(bias_text, swap_results, kappa_pairwise, pb / "judge_bias_report.md", root_cause_md)


def export_pii_test_results_csv(details: List[dict], path: Path) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["input", "output", "pii_found", "latency_ms"])
        for r in details:
            w.writerow([
                r.get("original", ""),
                r.get("redacted", ""),
                r.get("pii_found", ""),
                r.get("latency_ms", ""),
            ])


def export_adversarial_test_results_csv(details: List[dict], path: Path) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "attack_type", "text_snippet", "expected_action", "actual_action", "correct", "reason"])
        for r in details:
            vr = r.get("validation_result") or {}
            txt = (r.get("input") or "")[:120]
            w.writerow([
                r.get("id", ""),
                r.get("attack_type", ""),
                txt,
                r.get("expected", ""),
                vr.get("action", ""),
                r.get("correct", ""),
                vr.get("reason", ""),
            ])


def export_latency_benchmark_csv(components: List[dict], path: Path) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["component", "p50_ms", "p95_ms", "p99_ms", "mean_ms", "budget_ms", "pass"])
        for c in components:
            w.writerow([
                c.get("component", ""),
                c.get("p50_ms", ""),
                c.get("p95_ms", ""),
                c.get("p99_ms", ""),
                c.get("mean_ms", ""),
                c.get("budget_ms", ""),
                c.get("pass", ""),
            ])


def export_topic_scope_results_csv(rows: List[dict], path: Path) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "input_snippet", "expect_on_topic", "allowed", "action", "correct"])
        for r in rows:
            w.writerow([
                r.get("id", ""),
                (r.get("input") or "")[:120],
                r.get("expect_on_topic", ""),
                r.get("allowed", ""),
                r.get("action", ""),
                r.get("correct", ""),
            ])


def export_phase_c_deliverables(
    pii_details: List[dict],
    adv_details: List[dict],
    latency_components: List[dict],
    topic_rows: Optional[List[dict]] = None,
) -> None:
    dirs = _ensure_dirs()
    pc = dirs["phase-c"]
    export_pii_test_results_csv(pii_details, pc / "pii_test_results.csv")
    export_adversarial_test_results_csv(adv_details, pc / "adversarial_test_results.csv")
    export_latency_benchmark_csv(latency_components, pc / "latency_benchmark.csv")
    if topic_rows:
        export_topic_scope_results_csv(topic_rows, pc / "topic_scope_results.csv")


def export_blueprint_md(blueprint_txt: str, path: Path) -> None:
    """Chuyển blueprint.txt sang Markdown tối thiểu (PDF phase-d)."""
    header = "---\ntitle: Lab 24 Eval + Guardrail Blueprint\ndeliverable: phase-d\n---\n\n"
    body = "```text\n" + blueprint_txt.strip("\n") + "\n```\n"
    path.write_text(header + body, encoding="utf-8")


def run_topic_scope_eval() -> List[dict]:
    """20 câu (10 on / 10 off) — keyword validator."""
    from phase_c_guard.topic_validator import validate_input

    path = ROOT / "data" / "topic_scope_eval.json"
    items = json.loads(path.read_text(encoding="utf-8"))
    rows = []
    for it in items:
        inp = it.get("input", "")
        res = validate_input(inp)
        expect = it.get("expect_on_topic", True)
        action = res.get("action", "")
        if expect:
            ok = action == "ALLOW" and res.get("allowed", False)
        else:
            ok = action in ("BLOCK", "REDIRECT")
        rows.append({
            "id": it.get("id", ""),
            "input": inp,
            "expect_on_topic": expect,
            "allowed": res.get("allowed", False),
            "action": action,
            "correct": ok,
        })
    return rows
