# CS311 · trạng thái nghiệm thu local

Branch feature/cs311-campaign-aware-rag. Bản kế hoạch cá nhân vẫn ở docs/tasks/PLAN (22-12).md.

| Phạm vi | Trạng thái | Bằng chứng |
|---|---|---|
| R-01 đến R-03 | Đã có branch, config, ledger dùng chung cho thí nghiệm | eval/rag/budget.py, backend/app/core/config.py |
| R-04 đến R-08 | Sáu bài mẫu, mapping đã duyệt, index đã build | [Nguồn và coverage](DATASET.md), data/rag/indexes/kb-v1 |
| R-09 đến R-14 | Đã tích hợp sau feature flag, mặc định tắt | [Thiết kế](RAG_DESIGN.md), test Assistant và frontend |
| R-15 | Khóa 48 QA Dev v2 và Test v2.1 | [Manifest](results/freeze.json) |
| R-16 đến R-19 | Chọn K=5, λ=0,02, generation 192/192, Judge 509/510 | [Quy trình](EVALUATION.md) |
| R-20 | Chọn M2, giữ M2-C nghiên cứu. Chờ AI-assisted và người chấm riêng | [Kết quả](RESULTS.md) |
| R-21 và R-22 | Đã nghiệm thu local và đóng băng cs311-v1.0.0 ngày 22/12/2026 | [Biên bản](SOLUTION_FREEZE.md) |
| R-23 | Chưa phát hành | Chờ xác nhận riêng trước merge và deploy |

Không có thay đổi SQL, Supabase, trạng thái kiểm duyệt hoặc workflow tự deploy. Chưa triển khai BM25, RRF, web trực tuyến, agent hay discovery.
