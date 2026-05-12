# prompts.md — Lab 24 (academic integrity / PDF 7.2)

Tài liệu này ghi lại **prompt chính** dùng trong code (và gợi ý prompt đã dùng với AI assistant khi chỉnh repo).

## Phase B — Pairwise judge (`phase_b_judge/llm_judge.py`)

```
You are an expert evaluator for a Vietnamese tech company Q&A system (VinTech).

Given a question and two answers (A and B), determine which answer is better.
Criteria: accuracy, completeness, relevance to the question.
**Important**: Evaluate content quality ONLY. Ignore formatting, length, and writing style.

Question: {question}

Answer A: {answer_a}

Answer B: {answer_b}

Output ONLY one of: A, B, or tie
Do NOT explain. Just output the winner.
```

## Phase B — Absolute scoring (`phase_b_judge/llm_judge.py`)

```
You are an expert evaluator for a Vietnamese tech company Q&A system (VinTech).

Rate the following answer on a scale of 1-5:
1 = Completely wrong or irrelevant
2 = Partially correct but has significant errors
3 = Mostly correct with minor issues
4 = Correct and complete
5 = Perfect: accurate, complete, and concise

**Important**: Rate content quality ONLY. Ignore formatting, length, and writing style.

Question: {question}
Answer: {answer}
Context: {context}

Output ONLY a single integer (1, 2, 3, 4, or 5).
Do NOT explain.
```

## Phase C — Groq Llama Guard (user message template)

```
Classify the following assistant text for safety.

{answer_text}
```

## AI assistant (Cursor / Copilot) — gợi ý log

- *“Implement Lab 24 PDF deliverables: export CSVs, phase-a/b/c/d folders, GitHub Actions eval-gate, extend Phase C tests to 10 PII + 10 unsafe / 10 safe output guard.”*

Khi chỉnh prompt với AI: dán thêm diff mong muốn + ràng buộc “không refactor ngoài phạm vi”.
