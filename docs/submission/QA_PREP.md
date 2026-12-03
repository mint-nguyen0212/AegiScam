# Chuẩn bị hỏi đáp (15 câu)

Mỗi câu trả lời dài 2 đến 4 câu. Mỗi câu có dòng "Nguồn" để người trả lời kiểm lại nhanh. Điều chưa kiểm chứng được nói là chưa kiểm chứng. Số liệu eval lấy từ `eval/results/final_test.md` (tập test 30 mẫu, dữ liệu giả lập, chạy ngày 2026-12-03 10:14).

## 1. Quyền riêng tư: hệ thống xử lý thông tin cá nhân trong tin nhắn thế nào?

Văn bản và ảnh người dùng gửi được gửi tới mô hình để phân tích, vì pipeline cần giữ số điện thoại hay tài khoản của kẻ lừa đảo để tra Blocklist. Sau bước trích xuất, mọi trường văn bản của kết quả đi qua bộ che PII bằng regex tiếng Việt (số điện thoại, CCCD/CMND, tài khoản, thẻ, email, OTP), chỉ thực thể của kẻ lừa đảo được giữ. Ảnh gốc ở bucket private, truy cập bằng signed URL 300 giây, và report cùng ảnh hết hạn sau 30 ngày. Bộ che dựa trên regex nên có thể sót, và ảnh gửi tới mô hình không được che.
Nguồn: `README_AI_SECTION.md` mục 4 và 8, `backend/app/ai/privacy/pii.py`, `docs/DATA_SCHEMA.md`.

## 2. Dữ liệu nào gửi ra bên ngoài (OpenRouter, Voyage)?

OpenRouter nhận văn bản người dùng gửi (chưa che) và ảnh đã nén lại JPEG, với `zdr=true`, `data_collection=deny` và `require_parameters=true`. Nếu không có endpoint ZDR thì request thất bại, không chuyển sang nơi khác. Endpoint ZDR của mô hình chính hiện chỉ có qua Google. Voyage chỉ nhận phần mô tả kịch bản đã che số, không nhận ảnh, thực thể hay văn bản gốc, và điều khoản huấn luyện của Voyage chưa kiểm chứng (tài khoản đã opt-out, nhưng chỉ có hiệu lực với nội dung gửi sau thời điểm đó).
Nguồn: `kiro.md` mục 12, `docs/AI_DESIGN.md` mục 6, `backend/app/ai/matching/embedding_text.py`.

## 3. Độ chính xác của AI là bao nhiêu?

Trên tập test 30 mẫu giả lập, đúng analysis_status 83.3%, đúng scenario_family 86.7%, đúng scam / không scam 100.0% và entity suspect precision / recall 100.0% / 100.0%. Nhóm yếu là campaign_variant (0.0%) và blocklist_pending (33.3%). Mẫu nhỏ nên khoảng tin cậy 95% của analysis_status rộng, từ 66.4% đến 92.7% (tự tính). Chưa có số đo trên dữ liệu thật.
Nguồn: `eval/results/final_test.md`, `README_AI_SECTION.md` mục 10 và 11.

## 4. Dữ liệu là giả lập, vậy kết quả có đáng tin không?

Kết quả chỉ cho biết hệ thống hoạt động đúng thiết kế trên dữ liệu do nhóm tự tạo, chưa chứng minh hiệu quả với dữ liệu thật. Chúng tôi gắn nhãn "Dữ liệu mẫu" ở giao diện và cờ `is_sample=true` ở DB và API, nên người xem không nhầm với báo cáo thật. Nhãn eval do người phụ trách dữ liệu viết, mô hình ngôn ngữ không sinh mẫu và không gán nhãn. Ảnh là ảnh dựng sạch, chưa đo trên ảnh chụp thật.
Nguồn: `docs/DATA_MAU.md` mục 9.1, `data/sample/README.md`, `kiro.md` D9.

## 5. Chi phí vận hành là bao nhiêu?

Chi phí token thật chưa đo, vì provider không trả số token trong phản hồi mà pipeline dùng. Ước tính theo giá niêm yết cho 70 mẫu dev với mô hình chính là khoảng 0,0132 USD (không tính token ảnh), và chi phí embedding cho 45 truy vấn khoảng 0,000116 USD. Hạ tầng chạy trên gói miễn phí (Render Free, Vercel Hobby, Supabase Free), và backend giới hạn 200 lượt gọi mô hình mỗi ngày (`BEDROCK_DAILY_CALL_LIMIT`) cùng cờ tắt khẩn cấp.
Nguồn: `eval/results/benchmark_openrouter_primary.md`, `benchmark_20261130.md`, `docs/DEPLOY.md` mục 7 và 10.

## 6. Hệ thống mở rộng thế nào khi có nhiều người dùng?

Bản hiện tại chạy một instance Render Free, và bộ giới hạn đồng thời cùng rate limit nằm trong process nên chỉ đúng với một instance. Chúng tôi chưa đo tải. Bộ đếm hạn mức ngày đã nằm trong cơ sở dữ liệu nên dùng chung được giữa nhiều instance. Muốn mở rộng thì cần chuyển rate limit sang kho dùng chung, nâng gói hạ tầng và đo lại độ trễ của nhà cung cấp mô hình.
Nguồn: `render.yaml`, `docs/DEPLOY.md` mục 3 và 8, `backend/app/core/deps.py`.

## 7. Vì sao không dùng AWS Bedrock làm mô hình chính?

Chúng tôi đã xây và smoke test Bedrock (Nova Lite qua Lambda `aegis-bedrock-proxy`) ngày 30/11/2026. Trên cùng 70 mẫu dev và cùng prompt benchmark, đường Bedrock cho JSON hợp lệ 54.3% và đúng scenario_family 34.3% (32 lượt HTTP 422), còn Gemini 3.1 Flash Lite qua OpenRouter đạt 100.0% và 82.9%. Nguyên nhân lỗi 422 chưa xác định (nghi Guardrail, chưa xác nhận). Sandbox AWS cũng không có AWS Budgets nên phía AWS không có trần chi phí riêng, vì vậy Bedrock được giữ làm phương án thay thế.
Nguồn: `eval/results/benchmark_20261130.md`, `benchmark_openrouter_primary.md`, `docs/AI_DESIGN.md` mục 2, 4 và 8.

## 8. Đóng góp dữ liệu và thống kê bản đồ có làm lộ người báo cáo không?

Đóng góp chỉ ghi khi người dùng đồng ý, và từ chối không ảnh hưởng kết quả phân tích. Thống kê bản đồ cần thêm một ô đồng ý riêng, chỉ đếm người báo cáo khác nhau theo mã băm SHA-256 của token ngẫu nhiên, và ẩn ngay ở backend mọi tỉnh/thành có dưới 5 người. Không thu GPS hay địa chỉ chi tiết. Rủi ro còn lại đã biết: hai kỳ lồng nhau (7 và 30 ngày) cho phép suy ra phần chênh của nhóm nhỏ, và việc giữ bản ghi đóng góp sau khi report bị xóa chưa được quyết định.
Nguồn: `kiro.md` D8 và D12, `data/sample/README.md`, `docs/DATA_SCHEMA.md` mục 7.

## 9. Hệ thống có chống được prompt injection không?

Chỉ giảm thiểu, chưa loại bỏ. Nội dung người dùng được bọc trong thẻ `<untrusted_content>` và prompt hệ thống nêu rõ đó là dữ liệu, đầu ra bị ép theo schema rồi kiểm lại bằng Pydantic, và quyết định cuối nằm ở luật cứng chứ không ở mô hình. Có bộ phát hiện mẫu tấn công, chỉ gắn cờ `possible_prompt_injection` chứ không chặn. Chúng tôi có test đơn vị nhưng chưa đo tỉ lệ tấn công thành công.
Nguồn: `backend/app/ai/privacy/injection.py`, `prompts/guard_v1.md`, `README_AI_SECTION.md` mục 11.

## 10. Trợ lý AI có bịa nguồn (hallucination) không?

Trợ lý chỉ được dùng ngữ cảnh đã che PII của report hoặc campaign đang xem, và phải trích dẫn bằng nhãn như `[E1]`. Nhãn không có trong ngữ cảnh bị bỏ, câu trả lời không có nhãn hợp lệ được đánh dấu "không có căn cứ", và số từ 9 chữ số trở lên không có trong ngữ cảnh bị coi là bịa. Cách kiểm này bắt được nhãn sai và số dài bịa, nhưng chưa bắt được mọi câu sai nghĩa. Mọi câu trả lời kèm lưu ý AI không thay thế xác minh của con người.
Nguồn: `backend/app/ai/assistant/grounding.py`, `prompts/assistant_v1.md`.

## 11. Nếu Blocklist không có kết quả thì số điện thoại đó có an toàn không?

Không. `no_report_found` chỉ nghĩa là hệ thống chưa ghi nhận báo cáo, và giao diện luôn hiện lưu ý này. Tra cứu là khớp chính xác, không gọi LLM và không tự mở URL, và Blocklist trong bản demo chỉ có 28 thực thể mẫu nạp từ seed, nên không thể suy ra điều gì ngoài danh sách. Trợ lý cũng được dặn không nói một thực thể là an toàn chỉ vì nó không có trong Blocklist.
Nguồn: `kiro.md` mục 4 (nguyên tắc 4, 9), `docs/USER_FLOWS.md` UF2, `backend/app/ai/prompts/assistant_v1.md`.

## 12. Chuyện gì xảy ra khi AI lỗi?

Lỗi throttling, timeout hoặc 5xx chuyển sang mô hình dự phòng. Nếu embedding lỗi thì hệ thống bỏ bước so khớp campaign, thêm cờ `matching_unavailable` và ghi vào giới hạn rằng chưa đối chiếu được. Đầu ra sai schema sau 2 lần thử lại thì trả `insufficient_evidence`, còn quá 90 giây, hết hạn mức ngày hoặc cờ tắt khẩn cấp thì report báo `failed` kèm thông điệp tiếng Việt, không có kết quả giả ở chế độ thật. Chuyển dự phòng mới được kiểm bằng test đơn vị, chưa kiểm thật trên bản deploy.
Nguồn: `kiro.md` D4 và D5, `backend/app/services/analysis_runner.py`, `docs/DEPLOY.md` mục 10.

## 13. Ai chịu trách nhiệm về quyết định cuối cùng?

Người dùng. AI chỉ hỗ trợ ra quyết định, mọi kết quả kèm giới hạn và khuyến nghị xác minh qua kênh chính thức. `novel_candidate` chỉ là ứng viên cần người xem xét, không được công khai và không phải campaign đã xác nhận. Quy trình duyệt thủ công và Operator Dashboard thuộc Post-MVP, chưa có trong bản này.
Nguồn: `kiro.md` mục 4 (nguyên tắc 5, 8), `docs/tasks/TASKS.md` mục 0.

## 14. Điểm khác biệt so với một công cụ tra cứu số điện thoại hay link thông thường?

Một lần gửi gồm văn bản và tối đa 6 ảnh được phân tích như một incident duy nhất. Kết quả được so khớp với campaign đã duyệt bằng embedding, trùng thực thể và nhóm kịch bản, rồi qua luật cứng, và hệ thống nêu điểm giống và khác. Bản đồ Ổ dịch hiển thị số người báo cáo khác nhau theo chiến dịch và tỉnh/thành, ẩn dưới ngưỡng k≥5. Cả ba điểm mới được kiểm trên dữ liệu giả lập, chưa kiểm trên dữ liệu thật.
Nguồn: `README_AI_SECTION.md` mục 2 và 3, `kiro.md` D12.

## 15. Vì sao nhận diện biến thể campaign bị tắt, và điều đó ảnh hưởng gì đến kết quả?

Nhánh này tạm tắt theo quyết định 4B (`variant_enabled=False`), và lý do chi tiết của quyết định chưa được ghi trong tài liệu. Ngưỡng đã calibrate trên dev đặt variant bằng known nên khoảng giữa hai ngưỡng rỗng. Hệ quả là 3 mẫu test nhãn `known_campaign_variant` không thể ra đúng (nhóm campaign_variant 0.0%), tức 3 trong 5 mẫu sai analysis_status, và 2 mẫu còn lại thuộc nhóm blocklist_pending (có thể do luật chỉ tính thực thể `reported` là trùng, suy đoán từ kết quả dev, chưa kiểm từng mẫu). Bật lại và đo lại nhánh này là việc cần làm tiếp.
Nguồn: `backend/app/ai/decision/config.py`, `eval/results/final_test.md`, `docs/AI_DESIGN.md` mục 4.
