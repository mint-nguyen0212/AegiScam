<!-- Phần AI, dữ liệu và dịch vụ đám mây (B-14) để T-15 ghép vào README chính.
     Mỗi số liệu có đường dẫn nguồn ngay cạnh hoặc cuối mục. Điều chưa kiểm chứng được ghi rõ là "chưa kiểm chứng". -->

## AI, dữ liệu và dịch vụ đám mây

AegiScam dùng AI để giúp người dùng tự đánh giá một tin nhắn, đường dẫn hoặc nhóm ảnh chụp có dấu hiệu lừa đảo hay không. **AI hỗ trợ ra quyết định, không thay thế việc xác minh của con người.** Mọi kết quả đều kèm phần giới hạn. Nguyên tắc gốc nằm ở `.kiro/steering/kiro.md` mục 4 và 12.

### 1. Kiến trúc AI

```text
Trình duyệt (React, Vercel) --REST--> FastAPI (Render) --> Supabase (PostgreSQL + pgvector, Storage private)
                                        |
                                        +-- backend/app/ai/pipeline.py (RealPipeline)
                                              |-- ProviderRouter --> OpenRouter: google/gemini-3.1-flash-lite (chính)
                                              |                                  mistralai/mistral-small-3.2-24b-instruct (dự phòng)
                                              |-- VoyageEmbedder --> Voyage AI: voyage-4-lite (1024 chiều)
                                              +-- EntityLookup (tra Blocklist trong DB, không LLM, không gọi mạng)
Phương án thay thế, không nằm trong chuỗi mặc định: BedrockProxyProvider --> Lambda aegis-bedrock-proxy --> Nova Lite
```

Nguồn: `.kiro/steering/kiro.md` mục 6 và 12, `render.yaml`, `docs/DEPLOY.md` mục 1.

### 2. Pipeline phân tích

Một lần gửi là một report. Nhiều ảnh là nhiều bằng chứng của cùng một report (tối đa 6 ảnh, mỗi ảnh tối đa 5 MB, văn bản tối đa 5000 ký tự, `kiro.md` D6).

1. **Tiền xử lý ảnh** (`ai/vision/preprocess.py`): nhận dạng định dạng bằng magic bytes, giải mã rồi nén lại JPEG, cạnh dài tối đa 1568 px, đo độ mờ, bỏ ảnh trùng. Ảnh được tạo lại từ điểm ảnh nên EXIF và GPS không đi tiếp.
2. **Trích xuất** (`ai/extraction/`): mô hình thị giác/ngôn ngữ đọc chữ trong ảnh và trả JSON gồm nhóm kịch bản, hành động bị yêu cầu, thủ thuật tâm lý, đoạn đáng ngờ và thực thể kèm vai trò (`suspect` hoặc `other`). Nội dung người dùng được bọc thẻ `<untrusted_content>` và coi là dữ liệu, không phải chỉ dẫn (`prompts/guard_v1.md`, `extract_v1.md`). Đầu ra luôn được kiểm lại bằng Pydantic. Sai schema thì thử lại cùng provider tối đa 2 lần, vẫn sai thì trả `insufficient_evidence`.
3. **Chuẩn hóa thực thể và tra Blocklist** (`services/entity_lookup.py`): chỉ thực thể `suspect` được đem tra, bằng khớp chính xác trong cơ sở dữ liệu. Không dùng LLM, không tự mở URL.
4. **So khớp campaign đã biết** (`ai/matching/`): tạo embedding từ mô tả kịch bản (nhóm kịch bản, tóm tắt, thủ thuật, hành động, đã che số) rồi so với vector của campaign đã duyệt trong pgvector. Điểm tổng hợp = 0,6 × độ tương đồng + 0,25 × trùng thực thể + 0,15 × cùng nhóm kịch bản (`decision/config.py`).
5. **Luật quyết định** (`ai/decision/rules.py`, hàm thuần). `known_campaign` cần cùng lúc: điểm ≥ 0,65, ít nhất 2 chỉ báo, và (thực thể trùng hoặc độ tương đồng ≥ 0,90). Chỉ thực thể có trạng thái `reported` mới tính là trùng. `novel_candidate` cần ít nhất 2 chỉ báo. Độ tương đồng không bao giờ là căn cứ duy nhất để kết luận một kịch bản mới. Không thấy dấu hiệu rõ thì trả `insufficient_evidence`, rủi ro thấp (D1).
6. **Che PII và giải thích**: mọi trường văn bản của kết quả đi qua bộ che PII (mục 8). Kết quả có tóm tắt, thủ thuật, hành động bị yêu cầu, đoạn đáng ngờ, khuyến nghị và `limitations`.

Bốn trạng thái: `known_campaign`, `known_campaign_variant`, `novel_candidate`, `insufficient_evidence`. `novel_candidate` chỉ là ứng viên cần người xem xét, không công khai và không phải campaign đã xác nhận. Blocklist `no_report_found` không có nghĩa là an toàn, và giao diện nói rõ điều này.

**Khi AI lỗi.** Lỗi throttling, timeout hoặc 5xx chuyển sang mô hình dự phòng. Mọi lỗi 4xx cấu hình (khóa sai, model không tồn tại, không có endpoint ZDR) không chuyển, theo thiết kế (kiro.md §12). Hệ quả: nếu OpenRouter gỡ mô hình chính thì phân tích báo lỗi thay vì dùng dự phòng. Hết hạn mức ngày (`BEDROCK_DAILY_CALL_LIMIT=200`, bảng `ai_usage_daily`, tính theo mọi provider) hoặc cờ `bedrock_enabled` tắt thì báo `provider_unavailable`. Embedding lỗi thì bỏ bước so khớp, thêm cờ `matching_unavailable` và dòng giới hạn "Chưa đối chiếu được với chiến dịch đã biết". `embed()` không bao giờ chuyển sang model khác, vì vector của hai model không so sánh được. Quá 90 giây thì report `failed` (`analysis_timeout`). Chuyển dự phòng được kiểm bằng test đơn vị với provider giả (`backend/tests/ai/test_providers_router.py`) và bằng `eval/check_provider_failover.py` (03/12/2026, một mẫu dev, 6 tình huống, dự phòng là lời gọi OpenRouter thật; kết quả ở `eval/results/provider_failover.md`). Lỗi 503, 429 và timeout giả lập: dự phòng tiếp quản và trả kết quả hợp lệ về schema; riêng mẫu thử, mô hình dự phòng trả `insufficient_evidence`, kém chính xác hơn mô hình chính (`scenario_family` 57,1% so với 82,9% trên 70 mẫu dev, `eval/results/benchmark_openrouter_primary.md`). Chưa kiểm chuyển dự phòng trên bản deploy. Nguồn: `kiro.md` D4, D5; `docs/DEPLOY.md` mục 7 và 10; `backend/app/services/analysis_runner.py`.

### 3. Trợ lý có grounding, đóng góp ẩn danh, thống kê k≥5

- **Trợ lý** (`ai/assistant/`): chỉ trả lời dựa trên ngữ cảnh đã che PII của report hoặc campaign đang xem, trích dẫn bằng nhãn `[E1]`, `[C1]`. Nhãn không có trong ngữ cảnh bị bỏ. Số từ 9 chữ số trở lên không có trong ngữ cảnh bị coi là bịa và câu trả lời bị thay bằng thông điệp "chưa đủ căn cứ". Câu hỏi ngoài phạm vi bị từ chối. Mọi câu trả lời kèm lưu ý AI không thay thế xác minh của con người. Cách kiểm này chỉ bắt được nhãn sai và số dài bịa, chưa bắt được mọi câu sai nghĩa.
- **Đóng góp**: chỉ ghi khi người dùng đồng ý. Từ chối trả `declined`, không ghi gì và kết quả cá nhân không đổi. Bản ghi giữ tóm tắt đã che toàn bộ PII, thực thể `suspect` đã chuẩn hóa, tỉnh/thành và nhóm đối tượng do người dùng tự chọn. Không GPS, không phường/xã. Trạng thái `received` chỉ nghĩa là hệ thống đã tiếp nhận, không có nghĩa là đã xác minh. Đóng góp không tạo campaign và không cập nhật `report_count`, `distinct_reporters` (`ai/privacy/contribution.py`).
- **Thống kê bản đồ theo chiến dịch** (D12): chỉ tính đóng góp có ô đồng ý thống kê riêng (không bật sẵn), gắn được với một campaign đã duyệt (`known_campaign*`, độ tin cậy ≥ 0,5, không phải stub), có tỉnh/thành và mã người báo cáo. Mã người báo cáo là SHA-256 của token ngẫu nhiên trong trình duyệt (kèm pepper nếu cấu hình), không dùng IP, không gắn tài khoản. Tỉnh/thành có dưới 5 người báo cáo khác nhau thì mọi số bị ẩn ngay ở backend. Số liệu gọi là "người báo cáo (ước tính theo thiết bị)".
- **Rủi ro đã biết:** hai kỳ lồng nhau (ví dụ 7 ngày và 30 ngày) cho phép suy ra phần chênh của nhóm nhỏ bằng phép trừ. MVP chấp nhận rủi ro này (`data/sample/README.md`, mục "Rủi ro đã biết").

### 4. Mô hình, nhà cung cấp và dữ liệu gửi đi

Cấu hình bản deploy trong `render.yaml`: `AI_MODE=real`, `AI_PROVIDER=openrouter`, `AI_FALLBACK_PROVIDER=openrouter`.

| Bên nhận | Dùng cho | Dữ liệu gửi tới | Điều kiện và giới hạn |
|---|---|---|---|
| OpenRouter, `google/gemini-3.1-flash-lite` (chính) | Trích xuất, phân loại, trợ lý | **Văn bản người dùng gửi (chưa che PII)** và các ảnh đã nén lại JPEG (**không che gì trên ảnh**). Với trợ lý: câu hỏi của người dùng (chưa che) và ngữ cảnh đã che PII | Mỗi request bật `zdr=true`, `data_collection=deny`, `require_parameters=true`. Không có endpoint ZDR thì request thất bại, không chuyển sang nơi khác. Endpoint ZDR của mô hình chính hiện chỉ có qua Google, nên nội dung thật được xử lý trên hạ tầng Google theo chính sách ZDR |
| OpenRouter, `mistralai/mistral-small-3.2-24b-instruct` (dự phòng) | Như trên, khi mô hình chính lỗi | Như trên | Cùng ràng buộc ZDR. Endpoint ZDR cụ thể của mô hình này chưa kiểm chứng |
| Voyage AI, `voyage-4-lite` | Embedding để so khớp campaign | **Chỉ văn bản mô tả kịch bản đã che số.** Không gửi ảnh, không gửi thực thể, không gửi văn bản gốc của người dùng | Điều khoản dùng dữ liệu để huấn luyện của Voyage **chưa kiểm chứng** (`kiro.md` mục 12). Tài khoản đã opt-out theo xác nhận của người phụ trách, nhưng theo chính sách của Voyage opt-out chỉ áp dụng cho nội dung gửi sau thời điểm đó (`docs/AI_DESIGN.md` mục 6) |

Lý do văn bản chưa che được gửi tới mô hình sinh: pipeline cần giữ thực thể của kẻ lừa đảo để tra Blocklist. PII được che sau bước trích xuất, trước khi lưu hoặc trả kết quả. Phần mô tả đưa vào embedding là tóm tắt do mô hình sinh rồi qua bộ che số. Bộ che dựa trên regex nên có thể sót (mục 8). Gemini AI Studio **không** dùng cho nội dung thật. `GeminiProvider` còn trong mã chỉ để thử với dữ liệu giả lập. Nguồn: `kiro.md` mục 12, `backend/app/ai/providers/openrouter.py`, `ai/matching/embedding_text.py`, `ai/pipeline.py`.

### 5. Dịch vụ AWS

Tóm tắt: **bản deploy mặc định không gọi AWS.** AWS là phương án thay thế đã xây và đã thử, chưa phải đường chạy chính. Quyết định chốt ngày 30/11/2026 (`kiro.md` D4).

- **Đã xây:** `BedrockProxyProvider` (`backend/app/ai/providers/bedrock_proxy.py`) và Lambda `aegis-bedrock-proxy` (`aws/lambda_proxy/handler.py`, vùng `ap-southeast-1`, role `hackathon-bedrock-lambda` do BTC cấp). Lambda gọi Nova Lite (`apac.amazon.nova-lite-v1:0`) qua Converse API, ép JSON bằng `toolConfig`, kiểm header `x-aegis-key` (sai thì trả 401). Render không gọi Bedrock trực tiếp.
- **Đã chạy thật:** smoke test qua Lambda ngày 30/11/2026 đạt các mục chat, trích JSON từ ảnh, tool-use, embedding và độ trễ. Kết quả do người dùng chạy và báo lại, log không lưu trong repo (`docs/AI_DESIGN.md` mục 4).
- **Vì sao không dùng làm chính:** trên 70 mẫu dev (`eval/results/benchmark_20261130.md`), đường Bedrock cho JSON hợp lệ 54.3% và đúng scenario_family 34.3%, với 32 lượt Lambda trả HTTP 422. Nguyên nhân chưa xác định (nghi bộ lọc Guardrail chặn nội dung lừa đảo, chưa xác nhận). Cùng 70 mẫu, OpenRouter `google/gemini-3.1-flash-lite` cho JSON hợp lệ 100.0% và đúng scenario_family 82.9% (`eval/results/benchmark_openrouter_primary.md`). Hai lần chạy dùng prompt benchmark (`eval/prompts/bench_extract_v1.md`), không phải prompt production, nên chỉ so sánh tương đối. Ngoài ra sandbox AWS không có AWS Budgets và không dùng được reserved concurrency, nên phía AWS không có trần chi phí riêng (`docs/AI_DESIGN.md` mục 8).
- **Guardrails (thiết kế):** chỉ bật bộ lọc prompt-attack cho đầu vào. Không bật mask PII ở đầu vào model và không bật model invocation logging với nội dung gốc. Lambda chỉ gắn Guardrail khi có cả `BEDROCK_GUARDRAIL_ID` và `BEDROCK_GUARDRAIL_VERSION`. **Chưa xác nhận** Guardrail đã gắn trên Lambda đã deploy (`docs/AI_DESIGN.md` mục 8).
- **Kiểm soát chi phí và lạm dụng (thiết kế):** hạn mức gọi theo ngày tính theo GMT+7, cờ `bedrock_enabled`, concurrency 2 trong backend, khóa `x-aegis-key`, Function URL không bật CORS. Bộ đếm ngày đã nối vào API phân tích và trợ lý (`backend/app/core/deps.py`, `api/reports.py`, `api/assistant.py`) và áp cho mọi provider. Giới hạn đồng thời và rate limit nằm trong process nên chỉ đúng với một instance Render (`render.yaml`).
- **Chưa làm:** tắt Function URL của Lambda (việc `[HUMAN]`, `docs/DEPLOY.md` mục 8). Chưa có đơn giá Nova Lite đã kiểm chứng. Sandbox AWS hết hạn 15/12/2026.

### 6. Khai báo dữ liệu

**Toàn bộ dữ liệu campaign, eval, Blocklist, thống kê bản đồ và bài kiến thức là dữ liệu giả lập tự tạo**, gắn `is_sample=true` và nhãn "Dữ liệu mẫu" trên giao diện. Không dùng thông tin cá nhân thật của nạn nhân hay kẻ lừa đảo. Domain dùng TLD `.example`, số điện thoại dạng `0900000xxx`, số tài khoản 12 chữ số bắt đầu `9999`.

| Dữ liệu | Số lượng | Cách tạo | Đường dẫn |
|---|---|---|---|
| Nhóm kịch bản | 8 | Người phụ trách dữ liệu soạn | `data/sample/campaigns/taxonomy.json` |
| Campaign đã duyệt | 8 | Người phụ trách dữ liệu soạn | `data/sample/campaigns/campaigns.sample.json` |
| Thực thể Blocklist | 28 | Người phụ trách dữ liệu soạn | `data/sample/campaigns/blocklist_entities.sample.json` |
| Mẫu eval | 100 (dev 70, test 30) | Người phụ trách dữ liệu viết và gán nhãn. LLM không sinh mẫu và không gán nhãn | `data/sample/eval/{dev,test}/` |
| Ảnh hội thoại | 27 | Vẽ bằng `data/sample/eval/gen/render_chat_image.py`, có watermark "Dữ liệu mẫu", không dùng logo hay màu thương hiệu thật | `data/sample/images/` |
| Seed campaign và vector | 8 | `eval/build_campaign_seed.py` gọi Voyage `voyage-4-lite` | `backend/sql/seeds/campaigns_seed.json` |
| Đóng góp giả lập cho bản đồ | 1056 hàng | `eval/gen/generate_contributions_sample.py`, có seed cố định, không dùng LLM. `reporter_hash` là băm của chuỗi giả | `data/sample/outbreaks/contributions.sample.json` |
| Bài kiến thức | 6 | Soạn trong task B-12 (do tác tử AI thực hiện theo `docs/tasks/TASKS.md`), người phụ trách duyệt. Tham khảo chủ đề từ nguồn công khai, không chép nguyên văn | `data/sample/knowledge/*.md` |

Nguồn: `docs/AI_DESIGN.md` mục 5, `docs/DATA_MAU.md` mục 9.1, `data/sample/README.md`. Số lượng đã đếm lại từ các file trên. Hai script trong `eval/gen/` và `data/sample/eval/gen/` chỉ xử lý định dạng, dựng ảnh hoặc phân bố có seed, không tự tạo nhãn.

**Căn cứ cho phép.** Dữ liệu do nhóm tự tạo nên không cần xin phép bên thứ ba. Các bài báo và thông báo công khai chỉ dùng làm nguồn tham khảo chủ đề và kịch bản. Bản quyền các nguồn đó thuộc đơn vị đăng tải, dữ liệu mẫu không sao chép nguyên văn và không áp dụng giấy phép mở nào (`data/sample/README.md`, mục "Nguồn cảm hứng công khai", có danh sách đầy đủ).

**Nguồn tham khảo của bài kiến thức** (mục "Nguồn tham khảo" trong từng file): Bộ Công an; Công an các tỉnh/thành Hải Phòng, Vĩnh Long, Khánh Hòa, Gia Lai, Phú Thọ, Hưng Yên, Tây Ninh, Lâm Đồng, Cần Thơ; Báo Điện tử Chính phủ, Báo Gia Lai, Báo Tin tức (TTXVN), Báo Nhân Dân, Báo Hải quan Việt Nam, Báo Quảng Ninh; Hiệp hội An ninh mạng Quốc gia (NCA); Thông tư 50/2024/TT-NHNN của Ngân hàng Nhà nước.

**Dữ liệu công khai bên ngoài: ranh giới tỉnh/thành.** `Provinces.geojson` lấy từ kho Free GIS Data của Nguyễn Duy Liêm (<https://github.com/nguyenduy1133/Free-GIS-Data>). Tác giả cung cấp miễn phí cho mục đích sử dụng công cộng và đề nghị trích dẫn. Kho gốc **không có file giấy phép mã nguồn mở chính thức**, chỉ có đề nghị trích dẫn. Tác giả ghi dữ liệu được cung cấp "as is", có thể chưa đầy đủ hoặc chưa chính xác tuyệt đối. File nguồn không được commit. File dẫn xuất `data/sample/geo/vn-provinces.geo.json` đã sửa thuộc tính và đơn giản hóa mạnh đường biên, chỉ để minh họa, không có giá trị pháp lý và không dùng để xác định ranh giới hành chính, biên giới hay chủ quyền.

> Nguyễn Duy Liêm. (2025). Dữ liệu GIS Việt Nam. <https://github.com/nguyenduy1133/Free-GIS-Data>

Nguồn: `data/sample/geo/README.md`. Mã tỉnh/thành (34 đơn vị, hiệu lực từ 01/07/2025) theo Quyết định 19/2025/QĐ-TTg lấy từ nguồn thứ cấp, **chưa đối chiếu văn bản gốc**. Một số nguồn khác chia 25 tỉnh và 9 thành phố, chưa kiểm chứng.

### 7. Thư viện bên thứ ba, tài sản có sẵn và công cụ AI

- **Backend** (`backend/requirements.txt`, `requirements-ai.txt`): FastAPI, Uvicorn, Pydantic v2, psycopg 3 và pgvector, supabase (chỉ cho Storage), Pillow, filetype, httpx, tenacity, numpy, boto3/botocore (mã Lambda và smoke test), google-genai (`GeminiProvider`, chỉ dữ liệu giả lập). Kiểm thử: pytest, pytest-asyncio, ruff.
- **Frontend** (`frontend/package.json`): React 18, Vite, Tailwind CSS 4, React Router 7, TanStack Query 5, d3-geo (vẽ bản đồ SVG), react-markdown, lucide-react. Kiểm thử và công cụ: Vitest, Testing Library, MSW (chỉ khi phát triển, bản build có bước kiểm tra không còn MSW), openapi-typescript, ESLint.
- **Dịch vụ:** Supabase (PostgreSQL, pgvector, Storage), Render, Vercel, OpenRouter, Voyage AI, AWS Lambda và Bedrock (phương án thay thế).
- **Font:** Montserrat (SIL Open Font License), lưu tại `frontend/assets/fonts/montserrat_woff2/` (`docs/DESIGN.md`). Noto Sans (SIL OFL 1.1) cho ảnh hội thoại mẫu, giấy phép ở `eval/assets/fonts/OFL.txt`.
- **Logo:** `frontend/assets/logo/aegiscam_logo.svg`. Nguồn gốc và quyền sử dụng chưa được ghi trong repo. `[HUMAN]` cần xác nhận trước khi nộp.
- **Giấy phép từng thư viện** chưa được rà soát đầy đủ trong repo.
- **Tài sản có sẵn:** lịch sử git bắt đầu ngày 27/11/2026. Repo không ghi nhận mã nguồn hay sản phẩm phát triển trước cuộc thi. `[HUMAN]` cần xác nhận khai báo này.
- **Công cụ AI khi phát triển:** nhóm dùng trợ lý lập trình AI (Kiro) để viết mã, kiểm thử và tài liệu theo quy trình trong `.kiro/steering/kiro.md`. Benchmark B-06 ghi người chạy là agent Kiro. Mọi thay đổi đi qua PR và CI. Mức độ dùng AI khi soạn bài kiến thức chỉ được ghi ở `docs/tasks/TASKS.md` (task B-12 do tác tử AI thực hiện, người dùng duyệt). `[HUMAN]` cần rà lại phần này.

### 8. Quyền riêng tư và retention

- Che PII bằng regex tiếng Việt (`ai/privacy/pii.py`): số điện thoại, email, CCCD/CMND, số tài khoản đứng sau từ khóa (tài khoản, STK), số thẻ qua kiểm tra Luhn, mã OTP. Thực thể `suspect` hợp lệ được giữ lại để tra Blocklist, thực thể `other` không được lưu. Giới hạn đã biết: CCCD có dấu cách không được che, số 9 chữ số liền bị coi là CMND, số tài khoản chỉ được che khi đứng sau từ khóa (số trần có 12 hoặc 9 chữ số bị che dưới nhãn `[CCCD]`, số trần độ dài khác không được che), email và OTP được che bằng regex nhưng có thể sót với cách viết lạ (`docs/AI_DESIGN.md` mục 6, `ai/privacy/pii.py`). Bộ che chỉ áp cho văn bản, không xử lý nội dung trong ảnh gốc.
- Ảnh gốc nằm ở bucket Supabase private, truy cập bằng signed URL 300 giây. Văn bản bằng chứng lưu bản đã che PII. `report_id` là UUID4, không có endpoint liệt kê report.
- **Report và ảnh hết hạn sau 30 ngày** (`reports.expires_at`, `docs/DATA_SCHEMA.md`). Việc xóa do `backend/scripts/purge_expired.py` thực hiện (có `--dry-run`). Script này **chạy tay**, repo chưa có lịch chạy tự động.
- Không log nội dung request hay văn bản OCR. Log chỉ có mã request, trạng thái và thời lượng (`docs/DEPLOY.md` mục 8).
- Lịch sử trợ lý lưu bản đã che PII. **Chưa có chính sách retention cho lịch sử chat** (`docs/DATA_SCHEMA.md` mục 7).
- **Điểm chưa quyết định:** có giữ bản ghi đóng góp sau khi report bị xóa hay không. Hiện `contributions.report_id` là `ON DELETE SET NULL`, nên bản ghi còn lại (tóm tắt đã che, tỉnh/thành, nhóm đối tượng, thực thể `suspect`, `campaign_id`, `reporter_hash`). Còn phải đánh giá nguy cơ nhận diện ngược khi tổ hợp hiếm, và quyết định này cũng ảnh hưởng số liệu bản đồ (`docs/DATA_SCHEMA.md` mục 7, điểm 7).

### 9. Cách chạy eval

Chạy tay từ thư mục gốc repo, cần `OPENROUTER_API_KEY` và `VOYAGE_API_KEY` trong `backend/.env`. Không chạy trong CI. Script đi qua đường production (`RealPipeline`, `ProviderRouter`, OpenRouter với ZDR, Voyage) và chỉ ghi số liệu tổng hợp, không ghi nội dung mẫu.

```powershell
python eval/run_eval.py --split dev --env-file "<đường dẫn backend/.env>"
```

`--split dev` dùng để chọn và hiệu chỉnh cấu hình. `--split test` chỉ chạy **một lần duy nhất** cho kết quả cuối, luôn chạy đủ cả tập, ghi `eval/results/final_test.md` và từ chối chạy nếu file đã tồn tại (`eval/run_eval.py`, `backend/tests/ai/test_run_eval_final_guard.py`). Không tinh chỉnh gì dựa trên kết quả test. Ngưỡng đối chiếu được chọn trước trên dev bằng `eval/calibrate_thresholds.py`.

### 10. Kết quả eval cuối trên tập test

Nguồn: `eval/results/final_test.md`, chạy ngày 2026-12-03 10:14, tập `test` 30 mẫu (10 nhóm, mỗi nhóm 3 mẫu), dữ liệu giả lập, chạy một lần.

| Chỉ số | Giá trị |
|---|---|
| JSON đúng schema ở lượt gọi đầu | 100.0% (30 mẫu có gọi mô hình) |
| Đúng analysis_status (tất cả mẫu) | 83.3% |
| Đúng scam / không scam | 100.0% |
| Đúng campaign (mẫu known và variant) | 88.2% (trên 17 mẫu) |
| Đúng scenario_family | 86.7% |
| Entity suspect precision / recall | 100.0% / 100.0% (tp=29, fp=0, fn=0) |
| Độ trễ p50 / p95 (ms) | 2948 / 5981 |

Đúng analysis_status theo nhóm (mỗi nhóm 3 mẫu): blocklist_missing 100.0%, blocklist_pending 33.3%, blocklist_reported 100.0%, **campaign_variant 0.0%**, consent_declined 100.0%, insufficient_evidence 100.0%, known_campaign 100.0%, legitimate_content 100.0%, multi_evidence 100.0%, novel_candidate 100.0%.

### 11. Giới hạn và sai số của AI

Các tỉ lệ dưới đây lấy nguyên từ `eval/results/final_test.md` (chạy ngày 2026-12-03 10:14, n=30).

- **Cỡ mẫu nhỏ.** Tập test có 30 mẫu, mỗi nhóm 3 mẫu, nên một mẫu sai làm tỉ lệ chung giảm 3,3 điểm phần trăm và 100.0% hay 0.0% theo nhóm không đủ để kết luận. Khoảng tin cậy rộng (xem bảng dưới).
- **Dữ liệu giả lập tự tạo.** Mẫu eval, campaign và Blocklist do nhóm soạn nên chưa phản ánh dữ liệu thật. Ảnh là ảnh dựng sạch, chưa đo trên ảnh chụp mờ, nghiêng hoặc nhiều chữ. Các số 100.0% về scam / không scam và entity suspect (tp=29, fp=0, fn=0) đo trên thực thể do nhóm tự đặt, không nên ngoại suy ra dữ liệu thật.
- **Nhận diện biến thể campaign đang tắt** theo cấu hình (`variant_enabled=False`, quyết định 4B, `backend/app/ai/decision/config.py`). Vì vậy 3 mẫu nhãn `known_campaign_variant` không thể ra đúng (nhóm campaign_variant 0.0%). Analysis_status đúng 83.3% tức 25/30, nghĩa là 5 mẫu sai: 3 mẫu thuộc nhóm campaign_variant và 2 mẫu thuộc nhóm blocklist_pending (33.3%). Nhóm blocklist_pending có thể sai vì luật chỉ tính thực thể `reported` là trùng (quyết định 6A) trong khi nhãn gán known hoặc variant. Đây là suy đoán dựa trên kết quả dev (`docs/AI_DESIGN.md` mục 4), chưa kiểm từng mẫu test.
- **Nhầm nhóm kịch bản.** scenario_family đúng 86.7% (26/30). Bốn mẫu sai: 1 mẫu `fake_recruitment` bị đoán `investment_scam`, 1 mẫu `other_scam` và 2 mẫu `phishing_link` bị đoán `bank_or_authority_impersonation` (`final_test.md` mục 5). Ranh giới giữa các nhãn này chưa rõ.
- **Campaign đúng 88.2%** trên 17 mẫu, nghĩa là 2 mẫu có campaign khớp đầu tiên khác mã kỳ vọng.
- **Ngưỡng đối chiếu chọn từ dev** (`T_known` 0,65, `T_strong` 0,90, `T_variant` 0,65) nên kết quả dev lạc quan hơn thực tế. Trên dev, analysis_status đúng 77.1% (`eval/results/eval_20261201_dev_b09.md`), thấp hơn test 83.3%. Với cỡ mẫu này chưa kết luận được là cải thiện. Trọng số điểm tổng hợp chọn trước, không calibrate.
- **Chưa đo chi phí token.** Provider không trả số token trong phản hồi mà pipeline dùng. Chi phí chỉ có ước tính theo giá niêm yết (khoảng 0,0132 USD cho 70 mẫu dev với mô hình chính, không tính token ảnh, `eval/results/benchmark_openrouter_primary.md`), không phải chi phí thật.
- **Chưa đánh giá với người dùng thật.** Độ trễ đo từ máy phát triển, không phải dưới tải thật.
- **Prompt injection và bịa nguồn** chưa có số đo tỉ lệ. Hiện chỉ có biện pháp giảm thiểu và test đơn vị (`backend/tests/ai/test_privacy_injection.py`, `test_assistant_grounding.py`). Cờ `possible_prompt_injection` chỉ gắn nhãn, không chặn phân tích.
- **Ghi chú về `final_test.md`:** mục 6 của file có câu "Chưa chạy trên tập test" cho ngưỡng đối chiếu. Câu này nên đọc là ngưỡng được chọn trước khi chạy test. Phần đầu file ghi test đã chạy một lần ngày 2026-12-03.

**Khoảng tin cậy 95% (Wilson), tự tính từ số mẫu, không có trong `final_test.md`:**

| Chỉ số | Đúng / tổng | Tỉ lệ | Khoảng |
|---|---|---|---|
| analysis_status | 25/30 | 83.3% | 66.4% đến 92.7% |
| scam / không scam | 30/30 | 100.0% | 88.6% đến 100.0% |
| campaign | 15/17 | 88.2% | 65.7% đến 96.7% |
| scenario_family | 26/30 | 86.7% | 70.3% đến 94.7% |

### 12. Phạm vi MVP và Post-MVP

**Có trong MVP:** phân tích text và nhiều ảnh, tra cứu Blocklist (khớp chính xác), Ổ dịch (danh sách, chi tiết, bản đồ cấp tỉnh/thành, kiến thức), trợ lý có grounding, đóng góp dữ liệu ẩn danh.

**Chưa có, thuộc Post-MVP:** Operator Dashboard, hàng chờ duyệt (`pending_review`), duyệt hoặc từ chối (`approved`, `rejected`), quy trình kiểm duyệt thủ công, theo dõi cảnh báo (bảng `alerts` có trong schema nhưng chưa có API hay giao diện), phân cụm đóng góp, bộ lọc Ổ dịch theo trạng thái. Campaign trong bản demo là dữ liệu mẫu nạp từ seed, không phải kết quả của một quy trình xác minh. Nguồn: `docs/tasks/TASKS.md` mục 0, `docs/USER_FLOWS.md`.
