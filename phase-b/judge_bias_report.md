# Judge Bias Observations Report

## Summary metrics (quantified)

| Metric | Value |
|--------|-------|
| Items (pairwise) | 30 |
| Run1 (A listed first) — A wins | 14/30 = 46.7% |
| Cohen κ vs human (subset) | 0.1367 |
| Human–judge agreement | 46.7% |
| B wins when answer_b longer | 4/10 |

## Raw bias summary (from pipeline)

```text
=======================================================
JUDGE BIAS ANALYSIS REPORT
=======================================================

[Bias #1 — Position Bias]
  Swap consistency rate : 20.0% (6/30)
  ⚠  Low consistency → strong position bias
  → Action: apply swap-and-average on ALL pairwise evals

[Bias #2 — Length Bias]
  B wins when answer_b longer: 4/10 = 40.0%
  Mean len A=42 chars  B=43 chars
  ✅ No strong length–winner correlation in this batch
  → Mitigation: rubric instructs judge to ignore verbosity; strip markdown before judge.

[Bias #3 — Self-Enhancement Bias]
  → Mitigation: use cross-judge protocol (judge ≠ generator model)
  → Current judge: MOCK_MODE (no model family bias)

[Bias #4 — Style/Verbosity Bias]
  → Mitigation applied: strip markdown from answers before judging
=======================================================
```

## Mitigation applied

- Swap-and-average on every pairwise call.
- Judge prompt: score content only; ignore formatting/length.
- Optional: strip markdown before sending to judge API.

## Root cause analysis (κ < 0.6)

- Đối chiếu `human_winner` trong `phase-b/human_labels.csv` với cột `answer_a`/`answer_b` (đúng chiều).
- Mock judge có nhiễu ngẫu nhiên nhẹ; với κ thấp, chạy lại `python run_all.py --phase b --real`.
- Xem length/position metrics trong `judge_bias_report.md`; cân nhắc rubric chi tiết hơn.
