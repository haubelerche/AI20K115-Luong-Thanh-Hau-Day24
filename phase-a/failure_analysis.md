# Failure Cluster Analysis

Lab 24 — Phase A deliverable (RAGAS 4 metrics).

## Aggregate scores

| Metric | Score | Status |
|--------|-------|--------|
| faithfulness | 0.7416 | FAIL |
| answer_relevancy | 0.7327 | WARN |
| context_precision | 0.7776 | PASS |
| context_recall | 0.7959 | PASS |

## Bottom 10 Questions

| # | ID | Type | Q (truncated) | F | AR | CP | CR | Avg | Cluster |
|---|----|------|-----------------|--:|--:|--:|--:|----:|---------|
| 1 | q117 | multi_context | D?a v?o c? hai ?o?n th?ng tin, h?y x?c ??nh h?y t?ng h?p Mản | 0.29 | 0.41 | 0.69 | 0.69 | 0.52 | multi_failure |
| 2 | q257 | simple | M? t? ng?n ? VinTech VinCloud có bao nhiêu gói dịch vụ và gi | 0.34 | 0.37 | 0.72 | 0.66 | 0.52 | multi_failure |
| 3 | q119 | simple | Gi?i th?ch ng?n g?n v? Chính sách hoàn tiền trong 7 ngày đầu | 0.35 | 0.37 | 0.70 | 0.68 | 0.52 | multi_failure |
| 4 | q296 | reasoning | Gi? s? v? Nếu VinCloud downtime 12 giờ trong năm, khách hàng | 0.37 | 0.41 | 0.64 | 0.70 | 0.53 | multi_failure |
| 5 | q369 | reasoning | Suy ra v? Nếu VinCloud downtime 12 giờ trong năm, khách hàng | 0.28 | 0.53 | 0.61 | 0.71 | 0.53 | multi_failure |
| 6 | q307 | simple | Theo t?i li?u Doanh thu của VinTech năm 2023 là bao nhiêu tr | 0.30 | 0.41 | 0.69 | 0.72 | 0.53 | multi_failure |
| 7 | q415 | reasoning | Suy ra v? Nếu doanh thu VinTech tăng trưởng cùng tốc độ năm  | 0.40 | 0.38 | 0.61 | 0.76 | 0.54 | multi_failure |
| 8 | q317 | reasoning | H?y ??c t?nh Nếu doanh thu VinTech tăng trưởng cùng tốc độ n | 0.30 | 0.44 | 0.78 | 0.66 | 0.54 | multi_failure |
| 9 | q101 | reasoning | Ph?n t?ch v? cho bi?t Nếu doanh thu VinTech tăng trưởng cùng | 0.47 | 0.40 | 0.61 | 0.70 | 0.54 | multi_failure |
| 10 | q325 | multi_context | ??i chi?u c?c ?o?n li?n quan ?? n?u h?y ??i chi?u So sánh số | 0.48 | 0.36 | 0.61 | 0.74 | 0.55 | multi_failure |

## Clusters Identified

### Cluster: `off_topic_risk`

**Pattern:** Answer relevancy thấp — câu trả lời lệch khỏi intent câu hỏi.

**Examples:**
- "D?a tr?n c?c con s? sau, h?y x?c ??nh VinTech có tuân thủ quy định bảo vệ dữ liệu cá nhân của Việt Nam không n?u c?c th?"
- "M? t? ng?n xin h?y VinTech có bao nhiêu nhân viên trong ng? c?nh t?i li?u ?? cho? (simple 50)"

**Root cause (technical):**
- 33 / 450 questions assigned to this cluster at threshold 0.7.

**Proposed fix:**
- Thêm query rewrite (HyDE / multi-query) trước khi retrieve.
- Fine-tune cross-encoder re-ranker trên cặp (query, chunk) trong domain VinTech.

### Cluster: `retrieval_rank_risk`

**Pattern:** Context precision thấp — chunk không liên quan nằm trong top-k.

**Examples:**
- "Tr?nh b?y v? Chính sách hoàn tiền trong 7 ngày đầu của VinTech như thế nào trong ng? c?nh t?i li?u ?? cho? (simple 124)"
- "H?y ??c t?nh VinTech có tuân thủ quy định bảo vệ dữ liệu cá nhân của Việt Nam không n?u c?c th?ng s? kh?ng ??i? (reasoni"

**Root cause (technical):**
- 69 / 450 questions assigned to this cluster at threshold 0.7.

**Proposed fix:**
- Tăng `top_k` 3→5 và áp dụng Cohere Rerank v3 trước khi đưa vào LLM.
- Hybrid BM25 + dense vector với RRF fusion để giảm miss semantic.

### Cluster: `missing_info_risk`

**Pattern:** Context recall thấp — thiếu chunk chứa fact cần trả lời.

**Examples:**
- "T?ng h?p t? c?c context, h?y tr? l?i h?y ??i chi?u So sánh số nhân viên của VinTech và tỷ lệ nhân viên kỹ thuật với doan"
- "M? t? ng?n Rate limit của API VinTech cho gói Basic là bao nhiêu trong ng? c?nh t?i li?u ?? cho? (simple 10)"

**Root cause (technical):**
- 46 / 450 questions assigned to this cluster at threshold 0.7.

**Proposed fix:**
- Mở rộng chunk size + overlap (vd. 512→768 tokens, overlap 15%).
- Parent-child indexing: retrieve parent section khi child chunk match yếu.

### Cluster: `multi_failure`

**Pattern:** ≥2 metric fail — lỗi kết hợp retrieval + generation.

**Examples:**
- "Xin cho bi?t Chính sách hoàn tiền trong 7 ngày đầu của VinTech như thế nào ng?n g?n theo d? li?u cung c?p? (simple 29)"
- "D?a v?o c? hai ?o?n th?ng tin, h?y x?c ??nh So sánh số nhân viên của VinTech và tỷ lệ nhân viên kỹ thuật với doanh thu m"

**Root cause (technical):**
- 124 / 450 questions assigned to this cluster at threshold 0.7.

**Proposed fix:**
- Chạy failure-specific routing: nếu multi-hop → bật decomposition + sub-query retrieval.
- Giảm batch size eval để trace từng bước retriever/LLM trong Langfuse.
