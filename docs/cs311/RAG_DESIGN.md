# Campaign-aware RAG cho Assistant

Mục tiêu là kiểm tra lời khuyên có căn cứ khi người dùng chỉ hỏi “Có nên làm theo không?”. Báo cáo vẫn do Analysis Pipeline hiện có tạo. Trợ lý không tính lại risk hoặc tự mở chiến dịch.

## Ranh giới hệ thống

MoMo TechDay đã có React, FastAPI, phân tích bằng chứng, blocklist, Campaign Matching bằng pgvector, quyết định và Assistant M0 lấy E/C theo scope. CS311 bổ sung index offline, truy xuất in-memory, prompt v2, citation K, grounding mở rộng và thực nghiệm. Không thêm bảng vào Supabase.

```mermaid
flowchart TD
  A[6 bài mẫu] --> B[Chunk theo mục và nhánh]
  B --> D[Voyage document và chuẩn hóa L2]
  D --> I[kb-v1 trên đĩa]
  M[Mapping đã duyệt] --> I
  I --> R[Ma trận trong RAM]
  Q[Câu hỏi và scope] --> S[Report completed hoặc Campaign approved]
  S --> E[Context E và C]
  S --> V[Làm sạch và thêm ngữ cảnh nếu đủ]
  V --> U[Voyage query]
  U --> R
  R --> K[Top 5 trong giới hạn ký tự]
  E --> G[Prompt v2 và lịch sử theo phiên]
  K --> G
  G --> L[OpenRouter]
  L --> T[Grounding và citation]
  T --> F[React]
```

M1 dùng clean(q). M2 và M2-C thêm family, summary và actions nếu có scenario trong report. Với campaign scope hoặc thiếu bằng chứng, truy vấn chỉ dùng câu hỏi. Lịch sử phục vụ generation. Không chèn campaign ID, tên, mô tả hay match basis vào truy vấn.

Với vector khác 0, cos(q,d) = (q·d)/(‖q‖₂‖d‖₂). M2 dùng cos(q,d). Chỉ M2-C dùng cos(q,d) + 0,02 A(c,d), với A bằng 1 cho primary, 0,5 cho related/response và 0 khi không có liên kết hợp lệ. Ưu tiên override chunk, section rồi bài. Đây là điểm xếp hạng. M2 truyền candidate rỗng vào rank và không truy vấn approval cho boost kể cả khi có C.

## Luồng dữ liệu

1. Offline, load_topics đọc sáu Markdown. build_chunks nhóm tiêu đề, đoạn và danh sách. Xóa ví dụ giả lập, mục tham khảo, URL và hai nhận định cần kiểm chứng. Giữ riêng hai nhánh ngân hàng và bẫy thu hồi tiền. ID kết hợp slug, anchor và part. Phần thân tối đa 1.000 ký tự trước khi thêm tên bài và mục.
2. Tạo embedding Voyage-4-lite kiểu document, không cắt tự động. Lưu ma trận float32 chuẩn hóa L2, 32 × 1.024, 128 KiB dữ liệu vector. Cache offline theo model, chiều, loại, phiên bản chuẩn hóa và hash văn bản. Không có cache truy vấn người dùng trên đĩa.
3. create_app nạp index khi bật flag trong real mode. load kiểm tra checksum, canonical chunks và mapping, kích thước và norm. File NPY tắt pickle. Không gọi mạng khi khởi động. Với mỗi phiên bản mới, chạy từ backend bằng lệnh `python -m scripts.build_knowledge_index --version kb-v2 --embed` rồi đóng gói cả thư mục. Lệnh không ghi đè phiên bản đã có.
4. API tải report completed hoặc campaign approved. UUID session theo scope hiện có. get_retriever dùng provider của Assistant. M2 chỉ thêm family, summary tối đa 400 ký tự và ba actions tối đa 150 ký tự mỗi mục cho báo cáo đủ bằng chứng. Truy vấn không chứa report_id, nhãn gold hoặc title campaign do hệ thống thêm.
5. Voyage kiểu query, cosine bằng tích vô hướng trên vector đơn vị. M2-C dùng score = cosine + λ × affinity. Tra lại trạng thái approved khi dùng match báo cáo. Known/variant có mapping mới được cộng. Report stub, novel, insufficient hoặc matching_unavailable không được cộng. Campaign scope đã qua kiểm duyệt trực tiếp. Không lọc cứng theo family. Tie-break theo chunk_id.
6. Knowledge thêm vào sau E/C. Prompt v2 và validator dùng nhãn E, C, K theo lượt. K dùng slug#anchor, snippet 200 ký tự. Frontend chỉ tạo link nội bộ hợp lệ và mở tab riêng để giữ chat. Section chứa nhiều chunk có chung anchor.
7. Bảo vệ bằng che mẫu PII, bọc dữ liệu không tin cậy, giới hạn ngữ cảnh và kiểm tra nhãn, số dài, một số câu quy kết. Giới hạn ký tự E 5.000, C 1.600, history 4.000, K 4.000 hoặc Full 32.000. Ngân sách ký tự là xấp xỉ. Mô hình có thể hiểu sai và regex không phát hiện mọi PII. is_grounded không chứng minh nguồn hỗ trợ mọi claim. K chỉ dùng hướng dẫn chung.

## Hiển thị Knowledge Citation

Hợp đồng ChatCitation giữ nguyên. Snippet K mới bắt đầu bằng tên bài, dấu gạch ngang dài và tên đề mục trên một dòng. Phần tiếp theo lấy nội dung riêng của nhánh nếu có. Frontend hiển thị dòng đầu làm tiêu đề, giữ nhãn mẫu và có cách hiển thị dự phòng với snippet cũ. Nếu ba nguồn đầu không có K, tạm thay nguồn thứ ba bằng K đầu tiên trong bản thu gọn. Khi mở rộng, giữ đủ thứ tự nguồn gốc. Hai nhánh chung anchor vẫn mở cùng đề mục. Dùng prompt_chunk_ids khi cần truy vết tới đoạn.

## Cấu hình

| Biến | Mặc định |
|---|---|
| ASSISTANT_RAG_ENABLED | false |
| ASSISTANT_RAG_MODE | m2 |
| KNOWLEDGE_INDEX_VERSION | kb-v1 |
| KNOWLEDGE_TOP_K | 5 |
| KNOWLEDGE_CAMPAIGN_LAMBDA | 0.02, chỉ ở m2_c |
| KNOWLEDGE_RETRIEVAL_TIMEOUT_SECONDS | 5 |

Tắt flag khôi phục M0. Lỗi index, embed hoặc timeout quay về v2 chỉ có E/C. Lỗi tra approval bỏ boost. Không thêm bảng và không thay đổi ChatResponse. Runtime vẫn dùng hạn mức ngày và provider fallback hiện hữu. Ledger USD chỉ áp dụng cho runner thí nghiệm.
