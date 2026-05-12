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
