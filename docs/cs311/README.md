# AegiScam · CS311

Người dùng thường hỏi ngắn sau khi gửi bằng chứng. “Làm sao kiểm tra lại?” có thể liên quan đến một khoản vay hoặc lời mời tuyển dụng. Đồ án nghiên cứu cách dùng báo cáo để tìm đúng hướng dẫn và giúp người dùng tự đối chiếu nguồn.

**Sản phẩm chọn M2**. Khi bật RAG, Assistant bổ sung ngữ cảnh báo cáo vào truy vấn, chọn 5 đoạn từ 6 bài mẫu bằng cosine trên 32 vector Voyage-4-lite (1024 chiều) và cấp nguồn cho Gemini 3.1 Flash Lite. Campaign có thể xuất hiện trong câu trả lời. M2-C thử nghiệm ưu tiên theo Campaign, chỉ dùng khi chọn riêng. Không sửa hệ thống phân tích bằng chứng.

| Cần tìm | Tài liệu |
|---|---|
| Kiến trúc, phân tách MoMo và CS311, fallback | [Thiết kế](RAG_DESIGN.md) |
| Corpus, mapping và giới hạn provenance | [Dataset](DATASET.md) và [duyệt QA](QA_REVIEW.md) |
| So sánh sáu cấu hình, metric và giới hạn Judge | [Protocol](EVALUATION.md) và [Kết quả](RESULTS.md) |
| Chạy local, demo, rollback | [Kịch bản](DEMO.md) |
| Phiên bản cs311-v1.0.0 | [Biên bản đóng băng](SOLUTION_FREEZE.md) và [tiến độ](TASKS.md) |

Chỉ sử dụng fixture tổng hợp cho evaluation. Không dùng bài hướng dẫn để xác nhận danh tính, quy kết tội phạm hay gán hai vụ cho cùng tổ chức. Kết quả mô tả hiệu quả trên corpus nhỏ. Điểm người chấm và AI-assisted review riêng vẫn chưa có.
