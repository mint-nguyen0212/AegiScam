# Dàn ý slide kỹ thuật AegiScam (phần AI và hệ thống)

Dành cho phần trình bày kỹ thuật, ghép với dàn ý sản phẩm của T-15. Mỗi slide có tiêu đề, 3 đến 5 ý và một ghi chú cho người nói. Số liệu lấy từ `eval/results/final_test.md` (chạy 2026-12-03 10:14, 30 mẫu, dữ liệu giả lập) và các file ghi ở từng slide. Điều chưa kiểm chứng được nói thẳng trên slide, không bỏ qua.

## Slide 1. Vấn đề: người dùng chỉ có một tin nhắn và rất ít thời gian

- Tin nhắn, đường dẫn, ảnh chụp hội thoại đáng ngờ đến cùng lúc, thường qua nhiều ảnh của cùng một cuộc trò chuyện.
- Người dùng cần biết "nó có giống kịch bản đã biết không" và "nên làm gì tiếp", không cần một nhãn đúng/sai đơn lẻ.
- Tra cứu một số điện thoại hay tài khoản chỉ có ích khi biết "chưa có báo cáo" khác với "an toàn".
- Dữ liệu cộng đồng có ích nhưng chỉ khi không làm lộ người báo cáo.

Ghi chú người nói: mở bằng tình huống cụ thể (ba ảnh chụp một cuộc chat tuyển cộng tác viên). Không dùng con số thiệt hại, vì repo không có nguồn số liệu thiệt hại đã kiểm chứng.

## Slide 2. Giải pháp và phạm vi MVP

- Ba khu vực: Phân tích (text và nhiều ảnh), Tra cứu (Blocklist, khớp chính xác), Ổ dịch (campaign, kiến thức, bản đồ cấp tỉnh/thành).
- Thêm trợ lý hỏi đáp có căn cứ và đóng góp dữ liệu ẩn danh.
- Không cần đăng nhập để kiểm tra cơ bản. Từ chối đóng góp vẫn nhận kết quả phân tích.
- Chưa có trong MVP: Operator Dashboard, hàng chờ duyệt, kiểm duyệt thủ công, theo dõi cảnh báo.

Ghi chú người nói: nói ngay phần "chưa có" để ban giám khảo không hiểu nhầm. Nguồn: `docs/tasks/TASKS.md` mục 0, `docs/USER_FLOWS.md`.

## Slide 3. Kiến trúc

- Vercel (React) gọi Render (FastAPI) gọi Supabase (PostgreSQL + pgvector, Storage private).
- Lớp AI nằm sau các giao diện (`Protocol`): pipeline, provider, tra Blocklist, kho campaign. Đổi nhà cung cấp mà không sửa API.
- Mô hình sinh: OpenRouter `google/gemini-3.1-flash-lite` (chính) và `mistralai/mistral-small-3.2-24b-instruct` (dự phòng). Embedding: Voyage `voyage-4-lite`, 1024 chiều.
- AWS Lambda + Bedrock (Nova Lite) đã xây như phương án thay thế, không nằm trong chuỗi mặc định.

Ghi chú người nói: nhấn rằng bản deploy không gọi AWS và giải thích lý do ở slide 9. Nguồn: `render.yaml`, `docs/DEPLOY.md` mục 1, `kiro.md` mục 6.

## Slide 4. Pipeline phân tích

- Tiền xử lý ảnh (magic bytes, nén lại JPEG, bỏ ảnh trùng) rồi trích xuất bằng mô hình thị giác/ngôn ngữ, đầu ra kiểm lại bằng Pydantic.
- Chuẩn hóa thực thể và tra Blocklist bằng truy vấn chính xác, không dùng LLM, không tự mở URL.
- So khớp campaign đã duyệt bằng embedding, rồi luật quyết định (hàm thuần, có test) chọn một trong bốn trạng thái.
- Che PII mọi trường văn bản trước khi lưu hoặc trả về. Kết quả luôn kèm `limitations`.

Ghi chú người nói: mô hình đề xuất, luật quyết định kết luận. Mô hình không tự quyết `known_campaign`. Nguồn: `backend/app/ai/pipeline.py`, `decision/rules.py`.

## Slide 5. Điểm khác biệt 1: nhiều bằng chứng cho một incident

- Một lần gửi là một report. Nhiều ảnh là nhiều evidence của cùng report (tối đa 6 ảnh).
- Mô hình thấy toàn bộ ảnh và văn bản trong một lần gọi, nên nối được ngữ cảnh giữa các ảnh.
- Mỗi ảnh có tóm tắt riêng (chữ đọc được, chất lượng), ảnh trùng hoặc mờ được gắn cờ.
- Đoạn đáng ngờ trỏ về đúng evidence để người dùng tự đối chiếu.

Ghi chú người nói: demo `multi-003` (3 ảnh, kết quả `known_campaign`) nếu có. Trên tập test, nhóm multi_evidence đúng 100.0% nhưng chỉ có 3 mẫu. Nguồn: `final_test.md` mục 2, `docs/tasks/TASKS.md` (T-08).

## Slide 6. Điểm khác biệt 2: so khớp campaign đã biết, không dựa vào độ tương đồng đơn lẻ

- Điểm tổng hợp = 0,6 độ tương đồng embedding + 0,25 trùng thực thể + 0,15 cùng nhóm kịch bản.
- `known_campaign` cần điểm ≥ 0,65, ít nhất 2 chỉ báo, và thực thể trùng hoặc độ tương đồng ≥ 0,90. Chỉ thực thể `reported` mới tính là trùng.
- Độ tương đồng thấp không bao giờ là căn cứ để kết luận lừa đảo mới. `novel_candidate` cần chỉ báo cụ thể và không được công khai.
- Hệ thống nói rõ điểm giống và điểm khác với campaign khớp.

Ghi chú người nói: thừa nhận nhánh nhận diện biến thể đang tắt (`variant_enabled=False`), nên kết quả `known_campaign_variant` hiện không ra. Nguồn: `decision/config.py`, `decision/rules.py`.

## Slide 7. Điểm khác biệt 3: quyền riêng tư theo thiết kế

- Che PII bằng regex tiếng Việt (số điện thoại, CCCD/CMND, tài khoản, thẻ, email, OTP). Chỉ thực thể của kẻ lừa đảo được giữ để tra Blocklist.
- Ảnh gốc ở bucket private, signed URL 300 giây. Report và ảnh hết hạn sau 30 ngày (xóa bằng script chạy tay).
- Ba bên nhận dữ liệu và dữ liệu nào đi tới đâu được ghi rõ: OpenRouter với `zdr=true` và `data_collection=deny`, Voyage chỉ nhận văn bản đã che số.
- Không GPS, không phường/xã. Đóng góp chỉ khi người dùng đồng ý, và độc lập với việc phân tích.

Ghi chú người nói: nói luôn điều chưa kiểm chứng: điều khoản huấn luyện của Voyage, và endpoint ZDR của mô hình chính chỉ có qua Google. Ảnh gửi tới mô hình không được che PII. Nguồn: `README_AI_SECTION.md` mục 4 và 8.

## Slide 8. Điểm khác biệt 4: bản đồ theo chiến dịch với ngưỡng k≥5

- Câu hỏi bản đồ trả lời: "chiến dịch này đang được cộng đồng phát hiện tập trung ở tỉnh/thành nào".
- Số chính là số người báo cáo khác nhau (băm SHA-256 của token ngẫu nhiên trong trình duyệt), không phải số lượt.
- Tỉnh/thành dưới 5 người báo cáo khác nhau bị ẩn ngay ở backend. Số thật không xuống trình duyệt.
- Chỉ đóng góp có ô đồng ý thống kê riêng và gắn được campaign mới được đếm. Dữ liệu demo là dữ liệu mẫu (1056 hàng giả lập).

Ghi chú người nói: nói rõ đây là ước tính theo thiết bị, và rủi ro hai kỳ lồng nhau có thể suy ra phần chênh của nhóm nhỏ. MVP chấp nhận rủi ro này. Nguồn: `kiro.md` D12, `data/sample/README.md`.

## Slide 9. Vì sao OpenRouter là chính, không phải AWS Bedrock

- Cùng 70 mẫu dev, cùng prompt benchmark: Bedrock (qua Lambda) JSON hợp lệ 54.3%, đúng scenario_family 34.3%, với 32 lượt HTTP 422. Gemini 3.1 Flash Lite qua OpenRouter: 100.0% và 82.9%.
- Nguyên nhân 422 chưa xác định (nghi Guardrail chặn nội dung lừa đảo, chưa xác nhận).
- Phía AWS không có trần chi phí riêng trong sandbox (không có Budgets, không dùng được reserved concurrency).
- Bedrock vẫn được xây và smoke test thật (30/11/2026), giữ làm phương án thay thế.

Ghi chú người nói: trình bày như một quyết định dựa trên số đo, không như một đánh giá chung về AWS. Hai lần chạy dùng prompt benchmark, không phải prompt production. Nguồn: `eval/results/benchmark_20261130.md`, `benchmark_openrouter_primary.md`, `docs/AI_DESIGN.md` mục 2 và 8.

## Slide 10. Kết quả eval cuối trên tập test

- Tập test 30 mẫu (10 nhóm × 3), dữ liệu giả lập, chạy một lần, không tinh chỉnh sau khi xem kết quả.
- JSON đúng schema lượt đầu 100.0%. Đúng scam / không scam 100.0%. Entity suspect precision 100.0%, recall 100.0%.
- Đúng analysis_status 83.3%, đúng scenario_family 86.7%, đúng campaign 88.2% (trên 17 mẫu). Độ trễ p50 / p95 là 2948 / 5981 ms.
- Nhóm yếu: campaign_variant 0.0%, blocklist_pending 33.3%.

Ghi chú người nói: đọc cả điểm yếu. Khoảng tin cậy 95% của analysis_status là 66.4% đến 92.7% (tự tính, n=30). Nguồn: `eval/results/final_test.md`.

## Slide 11. Giới hạn và sai số

- Mẫu nhỏ (n=30) và dữ liệu do nhóm tự tạo: chưa phản ánh dữ liệu thật, ảnh là ảnh dựng sạch.
- Nhận diện biến thể campaign đang tắt: 3 trong 5 mẫu sai analysis_status thuộc nhóm này.
- Ngưỡng chọn từ dev nên số trên dev lạc quan. Chưa đo chi phí token, chưa đánh giá với người dùng thật.
- Bộ che PII dựa trên regex nên có thể sót. Chưa đo tỉ lệ thành công của prompt injection.

Ghi chú người nói: nói điều này trước khi bị hỏi. Kết luận: AI hỗ trợ ra quyết định, không thay thế xác minh của con người. Nguồn: `README_AI_SECTION.md` mục 11.

## Slide 12. Hướng mở rộng

- Bật và đo lại nhận diện biến thể campaign, sửa nhãn dev cho nhóm blocklist_pending hoặc đổi quyết định 6A.
- Đánh giá trên dữ liệu thật có căn cứ cho phép, ảnh chụp thật, và đo chi phí token thật.
- Post-MVP: Operator Dashboard, hàng chờ duyệt, kiểm duyệt thủ công đóng góp, phân cụm đóng góp, theo dõi cảnh báo.
- Vận hành: rate limit và hạn mức dùng kho chung thay vì trong process, lịch xóa dữ liệu hết hạn tự động, chính sách retention cho lịch sử chat.

Ghi chú người nói: đây là danh sách việc chưa làm, không phải tính năng đã có. Nguồn: `docs/tasks/TASKS.md` mục 0, `docs/DATA_SCHEMA.md` mục 7, `docs/DEPLOY.md`.
