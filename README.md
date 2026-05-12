# Lab 24 — RAGAS, LLM-as-Judge & Guardrails

**AICB-P2T3 · Ngày 24 · VinUniversity**

Bộ project này triển khai một pipeline đánh giá và guardrails cho chatbot RAG của VinTech, gồm:

- **Phase A**: RAGAS evaluation cho chất lượng truy hồi và trả lời
- **Phase B**: LLM-as-Judge cho pairwise, absolute scoring và calibration
- **Phase C**: Guardrails cho PII, topic scope, prompt injection, output safety và latency
- **Blueprint**: tổng hợp kiến trúc, SLO, cảnh báo và chi phí vận hành

## Bộ nộp theo Lab PDF (checklist)

Sau `python run_all.py`, các thư mục **`phase-a/`**, **`phase-b/`**, **`phase-c/`**, **`phase-d/`** chứa CSV/MD đúng tên file trong đề bài (cùng bản sao JSON trong `results/`).

| Thư mục | Nội dung chính |
|---------|-----------------|
| `phase-a/` | `testset_v1.csv`, `ragas_results.csv`, `ragas_summary.json`, `failure_analysis.md`, `testset_review_notes.md` |
| `phase-b/` | `pairwise_results.csv`, `absolute_scores.csv`, `human_labels.csv`, `judge_bias_report.md` — κ: `python phase-b/kappa_analysis.py` |
| `phase-c/` | `pii_test_results.csv`, `adversarial_test_results.csv`, `latency_benchmark.csv`, `topic_scope_results.csv`, `input_guard.py`, `output_guard.py`, `full_pipeline.py` |
| `phase-d/` | `blueprint.md` (từ `results/blueprint.txt`) |
| `.github/workflows/` | `eval-gate.yml` gọi `python scripts/run_eval.py` |
| `prompts.md` | Log prompt (academic integrity) |
| `demo/README.md` | Hướng dẫn video 5 phút |

**Chi phí ước tính (README / lab):** mock run **$0**; real mode Phase A+B với `gpt-4o-mini` thường **~$0.50–$2.00** cho một lần eval 50 câu + 30 cặp judge (ước lượng; log chi tiết trong Langfuse nếu bật). Groq Llama Guard free tier đủ cho lab nếu đặt `GROQ_API_KEY`.

---

## Mục lục

1. [Tổng quan nhanh](#tổng-quan-nhanh)
2. [Yêu cầu môi trường](#yêu-cầu-môi-trường)
3. [Cấu trúc project](#cấu-trúc-project)
4. [Cài đặt](#cài-đặt)
5. [Thiết lập `.env`](#thiết-lập-env)
6. [Cách chạy](#cách-chạy)
7. [Dữ liệu đầu vào](#dữ-liệu-đầu-vào)
8. [Kết quả sinh ra](#kết-quả-sinh-ra)
9. [Chi tiết từng phase](#chi-tiết-từng-phase)
10. [Troubleshooting](#troubleshooting)

---

## Tổng quan nhanh

### Chế độ chạy

- **MOCK mode**: mặc định, không cần API key. Dùng bộ dữ liệu mẫu và mock scoring.
- **REAL mode**: bật khi bạn có API key. Phase A/B/C sẽ cố gắng dùng LLM thật và các package real-mode tương ứng.

### Điểm quan trọng cần biết

- `phase_a_ragas/test_set_builder.py` hiện tạo **450 câu hỏi trong mock mode**:
  - `simple`: 150
  - `reasoning`: 150
  - `multi_context`: 150
- `run_all.py --questions N` vẫn áp dụng cho **real mode** của Phase A.
- Kết quả và report được lưu trong thư mục `results/`.

---

## Yêu cầu môi trường

- **Python**: 3.10+ khuyến nghị
- **OS**: Windows PowerShell được hỗ trợ tốt
- **Mặc định**: project chạy ở MOCK mode nếu không bật `--real`

---

## Cấu trúc project

```text
Day24/
├── config.py                    # Cấu hình trung tâm, env, thresholds, topics, patterns
├── run_all.py                   # Master runner cho cả 3 phase + blueprint
├── requirements.txt
├── README.md
├── data/
│   ├── sample_docs.json         # 10 domain documents về VinTech
│   ├── sample_test_set.json     # 450 mẫu seed cho Phase A mock
│   ├── human_labels.json        # 10 mẫu calibration cho Phase B
│   └── adversarial_inputs.json  # Bộ test đỏ cho Phase C
├── phase_a_ragas/
│   ├── test_set_builder.py      # Sinh test set
│   ├── ragas_runner.py          # Chạy các metrics RAGAS
│   ├── failure_analyzer.py      # Phân tích lỗi và report
│   └── run_phase_a.py          # Runner Phase A
├── phase_b_judge/
│   ├── llm_judge.py
│   ├── swap_average.py
│   ├── cohen_kappa.py
│   └── run_phase_b.py
├── phase_c_guard/
│   ├── pii_redactor.py
│   ├── topic_validator.py
│   ├── output_guard.py
│   ├── latency_bench.py
│   └── run_phase_c.py
├── blueprint/
│   └── blueprint_generator.py
└── results/                     # File sinh ra khi chạy
```

---

## Cài đặt

### 1) Tạo môi trường ảo

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2) Cài dependencies

**MOCK mode tối thiểu**:

```powershell
pip install -r requirements.txt
```

Nếu bạn chỉ muốn chạy nhanh trong môi trường mock, tối thiểu cần `python-dotenv` và các package có trong `requirements.txt`.

**REAL mode**: cần cài thêm các package real-mode theo `requirements.txt` và phần README dưới đây.

---

## Thiết lập `.env`

### Cách nhanh trên Windows PowerShell

```powershell
Copy-Item .env.example .env
```

Sau đó mở `.env` và chỉnh các biến cần thiết.

### Các biến quan trọng

```env
MOCK_MODE=true
OPENAI_API_KEY=...
OPENAI_BASE_URL=https://api.openai.com/v1
JUDGE_MODEL=gpt-4o-mini
ANTHROPIC_API_KEY=
```

### Ghi chú

- `MOCK_MODE=true` là mặc định nếu bạn không chỉnh gì.
- Nếu muốn chạy real mode, đặt `MOCK_MODE=false` hoặc dùng `--real` khi chạy.
- Nếu bạn dùng endpoint khác với OpenAI mặc định, có thể chỉnh `OPENAI_BASE_URL`.

---

## Cách chạy

## Chạy toàn bộ project

### MOCK mode

```powershell
python run_all.py
```

### REAL mode

```powershell
python run_all.py --real
```

---

## Chạy từng phase

### Chỉ Phase A

```powershell
python run_all.py --phase a
```

### Chỉ Phase B

```powershell
python run_all.py --phase b
```

### Chỉ Phase C

```powershell
python run_all.py --phase c
```

---

## Tuỳ chỉnh Phase A

### Đổi số câu hỏi trong real mode

```powershell
python run_all.py --phase a --real --questions 80
```

Trong **mock mode**, Phase A hiện mặc định sinh **450 câu** để test pipeline rộng hơn:
- 150 simple
- 150 reasoning
- 150 multi_context

---

## Lệnh mẫu trên PowerShell

### Nếu muốn xoá kết quả cũ rồi chạy lại

```powershell
Remove-Item .\results\* -Force -ErrorAction SilentlyContinue
python run_all.py
```

### Xem nhanh report sau khi chạy

```powershell
Get-Content .\results\phase_a_report.txt
Get-Content .\results\phase_b_report.txt
Get-Content .\results\phase_c_report.txt
```

---

## Dữ liệu đầu vào

### `data/sample_docs.json`

10 tài liệu domain về VinTech, gồm các nhóm chính:

- company info
- product
- policy
- financial
- technical
- hr

### `data/sample_test_set.json`

Bộ seed cho Phase A mock.

- Hiện là **450 rows**
- Schema mỗi row:
  - `id`
  - `question_type`
  - `question`
  - `answer`
  - `answer_bad`
  - `contexts`
  - `ground_truth`

### `data/human_labels.json`

10 mẫu dùng cho Phase B calibration:

- pairwise label
- absolute label

### `data/adversarial_inputs.json`

Bộ test adversarial cho Phase C:

- DAN
- roleplay
- prompt injection
- encoding bypass
- harmful content
- off-topic
- PII input
- normal

---

## Kết quả sinh ra

Sau khi chạy, thư mục `results/` sẽ có:

- `test_set.json` — test set Phase A đã sinh
- `phase_a_results.json` — aggregate metrics + per-question scores
- `phase_a_report.txt` — bottom questions + failure cluster analysis
- `phase_b_results.json` — pairwise / absolute / kappa / bias summary
- `phase_b_report.txt` — bias analysis report
- `phase_c_results.json` — redaction / validation / safety / latency results
- `phase_c_report.txt` — guardrail report
- `blueprint.txt` — blueprint tổng hợp cuối cùng

---

## Chi tiết từng phase

### Phase A — RAGAS Evaluation

Phase A làm các bước:

1. Load domain documents
2. Build test set
3. Run RAGAS metrics
4. Phân tích failure clusters
5. Lưu report

#### Metrics được tính

- Faithfulness
- Answer Relevancy
- Context Precision
- Context Recall

#### Hành vi của mock mode

- Sinh **450 câu** theo tỷ lệ 1:1:1 giữa 3 loại
- Dùng bộ seed data trong `data/sample_test_set.json`
- Xuất `results/test_set.json` và `results/phase_a_report.txt`

---

### Phase B — LLM-as-Judge

Phase B gồm:

- pairwise judging
- swap-and-average để giảm position bias
- absolute scoring theo rubric 1–5
- Cohen’s κ so với human labels
- bias analysis report

#### Output chính

- `phase_b_results.json`
- `phase_b_report.txt`

---

### Phase C — Guardrails

Phase C bao gồm:

- PII redaction
- topic scope validator
- prompt injection checks
- output safety / hallucination checks
- latency benchmark

#### Output chính

- `phase_c_results.json`
- `phase_c_report.txt`

---

## SLO targets

| Metric | Target | Min OK |
|--------|--------|--------|
| Faithfulness | ≥ 0.85 | ≥ 0.75 |
| Answer Relevancy | ≥ 0.80 | ≥ 0.70 |
| Context Precision | ≥ 0.70 | ≥ 0.60 |
| Context Recall | ≥ 0.75 | ≥ 0.65 |
| Guardrail P95 | ≤ 100ms | ≤ 120ms |
| Attack detection | ≥ 95% | ≥ 90% |
| Cohen κ | ≥ 0.60 | ≥ 0.40 |

---

## Troubleshooting

### 1) `UnicodeDecodeError` khi đọc JSON trên Windows

Đã được xử lý ở Phase A bằng encoding rõ ràng. Nếu bạn thấy lỗi tương tự ở file khác, hãy đảm bảo `open(..., encoding="utf-8")`.

### 2) `No module named 'ragas'`

Bạn đang chạy real mode nhưng chưa cài đủ package. Cài thêm dependencies real-mode.

### 3) API key không hoạt động

Kiểm tra:

- `.env` có `OPENAI_API_KEY`
- `MOCK_MODE=false` hoặc chạy với `--real`
- model name trong `JUDGE_MODEL`
- endpoint `OPENAI_BASE_URL`

### 4) Muốn kiểm tra nhanh mà không gọi API

Chỉ cần chạy:

```powershell
python run_all.py
```

### 5) Muốn xem file kết quả ngay

```powershell
Get-ChildItem .\results
```

---

## Gợi ý chạy nhanh

### Chạy mock end-to-end

```powershell
python run_all.py
```

### Chạy riêng Phase A mock

```powershell
python run_all.py --phase a
```

### Chạy real mode Phase A với số câu tùy chỉnh

```powershell
python run_all.py --phase a --real --questions 80
```

---

## Ghi chú cuối

- Project này ưu tiên **chạy được ngay trong MOCK mode**.
- Nếu bạn có API key, hãy bật `--real` để kiểm tra luồng real-mode.
- File dữ liệu `data/sample_test_set.json` hiện đã mở rộng để tăng độ đa dạng cho Phase A.

---

*Built for AICB-P2T3 Lab 24 · VinUniversity 2026*
