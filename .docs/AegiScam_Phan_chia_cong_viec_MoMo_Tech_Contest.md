# AegiScam — Phân chia công việc & Project Handoff
**MoMo Tech Contest 2026 · Phiên bản 1.1 · 26/11/2026**

> Tài liệu phối hợp dành cho đội 2 thành viên. Mục tiêu là thống nhất phạm vi MVP, hiểu các user flow, chốt kiến trúc kỹ thuật và chia đầu việc có thể bàn giao/kiểm thử độc lập. Đây là kế hoạch triển khai nội bộ; đề thi chính thức và FAQ của BTC luôn được ưu tiên nếu có khác biệt.

---

## 1. Tổng quan dự án

### 1.1. Định vị

**AegiScam** là nền tảng hỗ trợ người dùng nhận diện, tra cứu và theo dõi các kịch bản lừa đảo dựa trên bằng chứng, dữ liệu cộng đồng và AI.

Sản phẩm tập trung vào ba khu vực chức năng:

1. **Phân tích:** kiểm tra văn bản và/hoặc nhiều ảnh thuộc cùng một sự việc; trích xuất dấu hiệu, đối chiếu kịch bản đã biết và đưa ra khuyến nghị.
2. **Tra cứu:** tra cứu chính xác URL/domain, số điện thoại hoặc tài khoản ngân hàng với dữ liệu đã ghi nhận.
3. **Ổ dịch:** theo dõi campaign/cảnh báo đã được duyệt, xem chi tiết, thư viện kiến thức và bản đồ phân bố báo cáo.

### 1.2. Giá trị cốt lõi

- Không chỉ kiểm tra từng thực thể riêng lẻ mà còn tìm mối liên hệ giữa hành vi, bằng chứng và các campaign.
- AI đóng vai trò hỗ trợ ra quyết định, không thay thế xác minh của con người.
- Báo cáo đóng góp là tự nguyện; dữ liệu chỉ được đưa vào luồng tình báo cộng đồng khi người dùng đồng ý và phải qua xử lý/kiểm duyệt phù hợp.
- Thống kê ổ dịch phản ánh **lượt báo cáo hệ thống ghi nhận**, không đại diện toàn bộ số vụ lừa đảo hay số nạn nhân thực tế.

### 1.3. Nguyên tắc sản phẩm cần giữ

- Không đăng nhập vẫn sử dụng được các chức năng kiểm tra cơ bản.
- Một lần gửi là một **Report/Incident**; nhiều ảnh là nhiều **Evidence** của cùng report.
- Phân tích cá nhân không phụ thuộc việc người dùng có đồng ý đóng góp dữ liệu hay không.
- Không tìm thấy trong Blocklist **không đồng nghĩa an toàn**.
- `novel_candidate` chỉ là ứng viên cần xem xét, không phải campaign mới đã xác nhận.
- Campaign và Alert là hai thực thể khác nhau; chỉ Alert/cảnh báo đã được duyệt mới công khai.
- Dữ liệu demo phải gắn nhãn rõ **“Dữ liệu mẫu”**.

---

## 2. Tóm tắt thể lệ MoMo Tech Contest 2026

### 2.1. Điều kiện và tổ chức đội

- Đối tượng: sinh viên đang theo học tại trường đại học/cao đẳng ở Việt Nam, quốc tịch Việt Nam, từ đủ 18 đến 23 tuổi tại thời điểm đăng ký.
- Đội có tối thiểu 2 và tối đa 3 thành viên.
- Mỗi thí sinh chỉ tham gia một đội.
- Đội phải chỉ định một Trưởng nhóm làm đầu mối đăng ký, nộp bài và liên hệ BTC.
- Thành viên đội tự thỏa thuận quyền sở hữu sản phẩm và cách phân chia giải thưởng.
- BTC có quyền xác minh điều kiện tham gia; cần cung cấp giấy tờ hợp lệ khi được yêu cầu.

### 2.2. Lịch trình chính

| Mốc | Thời gian (GMT+7) |
|---|---|
| Mở đăng ký | 13/11/2026 – 10:00 |
| Công bố đề thi | 20/11/2026 – 10:00 |
| Đóng đăng ký đội | 27/11/2026 – 23:59:59 |
| Hạn gửi câu hỏi làm rõ đề | 27/11/2026 – 23:59:59 |
| Hạn nộp bài | **03/12/2026 – 23:59:59** |
| Công bố 5 đội vào chung kết | Trong ngày 08/12/2026 |
| Chung kết và trao giải | 11/12/2026, trực tiếp tại TP.HCM |

Kênh chính thức: `techday.momo.vn` và `techday@mservice.com.vn`. Trưởng nhóm cần theo dõi email, kể cả thư mục Spam, và website cuộc thi.

### 2.3. Yêu cầu nộp bài và tài nguyên

- Mỗi đội chỉ được ghi nhận một bài dự thi hợp lệ; nếu nộp nhiều lần trước hạn, BTC chấm bản nộp gần nhất.
- Thành phần có thể bao gồm mã nguồn, video demo, slide và tài liệu khác theo đúng định dạng/giới hạn của đề thi.
- BTC phải truy cập, kiểm tra và sử dụng được sản phẩm; đội cần duy trì khả năng truy cập/vận hành đến hết ngày Techday.
- Sau hạn nộp không được sửa, thay thế, bổ sung hoặc cập nhật bài đã nộp.
- Có thể sử dụng thư viện, công cụ, dataset, mô hình và mã nguồn có sẵn nếu giấy phép/điều khoản cho phép, trừ khi đề thi quy định khác.
- README phải khai báo dữ liệu cá nhân/doanh nghiệp: nguồn, phạm vi sử dụng và căn cứ cho phép (công khai, giấy phép, đồng ý hoặc đã ẩn danh).
- Không được nộp sản phẩm đã phát triển trước cuộc thi cho chính bài toán của đề. Tài sản có sẵn dùng làm nền tảng phải được khai báo.
- Không chia sẻ mã nguồn bài thi cho đội khác trong thời gian cuộc thi.

### 2.4. Tiêu chí chấm

| Tiêu chí | Ý nghĩa khi thiết kế AegiScam |
|---|---|
| Sáng tạo | Thể hiện điểm khác biệt: phân tích nhiều bằng chứng cùng incident, liên kết entity–hành vi–campaign, giải thích có căn cứ. |
| Chất lượng & mức độ hoàn thiện | Demo chạy ổn định, luồng chính hoàn chỉnh, dữ liệu mẫu hợp lý, UI dễ hiểu, không có nút/chức năng giả. |
| Tiềm năng tác động | Có thể mở rộng dữ liệu, số người dùng và năng lực phát hiện; có cơ chế bảo vệ quyền riêng tư và kiểm duyệt. |

### 2.5. Chung kết và giải thưởng

- Vòng sơ khảo chọn 5 đội có điểm cao nhất.
- Chung kết tổ chức trực tiếp; các thành viên phải có mặt theo yêu cầu để thuyết trình và trả lời câu hỏi.
- Giải thưởng công bố trong thể lệ: Giải Nhất 50 triệu, Giải Nhì 30 triệu, Giải Ba 20 triệu đồng (đã gồm thuế); BTC khấu trừ thuế theo quy định.
- Quyền sở hữu bài dự thi thuộc các thành viên là tác giả; đội cấp cho BTC quyền sử dụng không độc quyền, miễn phí, không giới hạn thời gian cho các mục đích liên quan cuộc thi như nghiên cứu, quảng bá, giáo dục và truyền thông.
- Tự chịu trách nhiệm về giấy phép mã nguồn mở, dữ liệu, tài nguyên bên thứ ba và nội dung AI tạo ra.

**Việc cần làm ngay:** xác nhận đăng ký đội hợp lệ; đọc đề thi và FAQ mới nhất; gửi câu hỏi chính thức trước 27/11 nếu có điểm chưa rõ; thống nhất bằng văn bản quyền sở hữu và phân chia giải thưởng nội bộ.

---

## 3. User Flow — tổng quan chức năng

Ba luồng chính cần được triển khai và liên kết thành một trải nghiệm thống nhất.

### 3.1. Luồng tổng thể

```text
Trang chủ
 ├── Phân tích
 │    ├── Nhập văn bản / tải một hoặc nhiều ảnh
 │    ├── Preview, sắp xếp, xóa bằng chứng
 │    ├── Xác nhận gửi → OCR/Vision → trích xuất cấu trúc
 │    ├── Liên kết ngữ cảnh → AI phân tích kịch bản
 │    ├── Đối chiếu campaign → Kết quả
 │    ├── AI Assistant giải thích / tư vấn
 │    └── Tùy chọn đóng góp báo cáo đã ẩn danh
 │
 ├── Tra cứu
 │    ├── Chọn URL/domain / số điện thoại / tài khoản ngân hàng
 │    ├── Nhập dữ liệu → chuẩn hóa → kiểm tra hợp lệ
 │    ├── Exact lookup trong Blocklist
 │    └── Kết quả: đã ghi nhận / chưa ghi nhận / đang xác minh
 │
 └── Ổ dịch
      ├── Dashboard / danh sách campaign
      ├── Bộ lọc thời gian, kịch bản, nhóm đối tượng
      ├── Chi tiết campaign / timeline / dấu hiệu / bằng chứng ẩn danh
      ├── Thư viện kiến thức
      └── Bản đồ tỉnh/thành → thống kê khu vực → campaign liên quan
```

### 3.2. Flow Phân tích

**Mục tiêu:** phân tích một sự việc đáng ngờ từ văn bản hoặc nhiều ảnh có cùng ngữ cảnh.

| Bước | Màn hình/xử lý | Kết quả cần có |
|---|---|---|
| 1 | Chọn Phân tích | Mở màn hình nhập liệu |
| 2 | Dán văn bản hoặc tải nhiều ảnh | Tạo danh sách Evidence |
| 3 | Preview, sắp xếp, xóa ảnh | Người dùng xác nhận đúng bằng chứng |
| 4 | Xác nhận gửi | Tạo `report_id`, lưu evidence riêng tư |
| 5 | OCR/Vision và tiền xử lý | Trích text, loại trùng, che PII |
| 6 | Trích xuất cấu trúc | Scenario, hành động được yêu cầu, thủ thuật tâm lý, entity, bằng chứng |
| 7 | Đối chiếu | Exact entity lookup + campaign matching |
| 8 | Trả kết quả | Trạng thái, mức cảnh báo, giải thích, evidence spans, khuyến nghị |
| 9 | AI Assistant | Hỏi đáp dựa trên context của report |
| 10 | Đóng góp (tùy chọn) | Xin consent; chỉ đưa vào pipeline cộng đồng khi đồng ý |

**Bốn trạng thái phân tích:**

- `known_campaign`: khớp đủ mạnh với campaign đã được duyệt; hiển thị căn cứ khớp.
- `known_campaign_variant`: có điểm giống và khác với campaign hiện có; không khẳng định là cùng chiến dịch.
- `novel_candidate`: chưa khớp campaign hiện có; chỉ là ứng viên cần xem xét.
- `insufficient_evidence`: đầu vào thiếu hoặc chất lượng thấp; yêu cầu bổ sung/kiểm tra thủ công.

**Các điểm nối quan trọng trong sơ đồ:** kết quả phân tích dẫn đến AI Assistant; người dùng có thể quay lại chỉnh bằng chứng; đóng góp dữ liệu là nhánh tùy chọn, không phải điều kiện để xem kết quả.

### 3.3. Flow Tra cứu Blocklist

**Mục tiêu:** kiểm tra nhanh thực thể có trong dữ liệu ghi nhận hay không.

```text
Trang chủ → Tra cứu
       ↓
Chọn loại thông tin
       ├── URL / Domain
       ├── Số điện thoại
       └── Tài khoản ngân hàng
       ↓
Nhập giá trị → Chuẩn hóa → Kiểm tra hợp lệ
       ↓
Exact lookup trong PostgreSQL
       ↓
Kết quả
       ├── reported: đã có báo cáo/được ghi nhận
       ├── pending_verification: có báo cáo, đang chờ xác minh
       └── no_report_found: chưa tìm thấy báo cáo
       ↓
Chi tiết và khuyến nghị / gửi báo cáo bổ sung nếu cần
```

- Đây là truy vấn dữ liệu chính xác; **không cần gọi LLM** cho thao tác lookup cơ bản.
- Chuẩn hóa theo từng loại entity trước khi truy vấn.
- `no_report_found` chỉ có nghĩa là chưa có dữ liệu trong AegiScam, không chứng minh thực thể an toàn.
- Không tự động mở URL đáng ngờ từ backend.

### 3.4. Flow Ổ dịch

**Mục tiêu:** cung cấp góc nhìn cộng đồng về các campaign đã được duyệt và kiến thức phòng tránh.

Các nhánh chức năng:

1. **Dashboard và danh sách campaign:** xem trạng thái, thời gian ghi nhận, lượt báo cáo; lọc theo thời gian, kịch bản, nhóm đối tượng.
2. **Chi tiết campaign:** tổng quan, timeline, thủ thuật, dấu hiệu nhận diện, bằng chứng mẫu đã ẩn danh, entity và biến thể liên quan.
3. **Thư viện kiến thức:** danh mục chủ đề như tuyển dụng giả, mạo danh ngân hàng/cơ quan, đầu tư, vay/ứng tiền, phí trước, phishing; mỗi chủ đề có ví dụ, checklist, cách xác minh và xử lý.
4. **Bản đồ ổ dịch:** bản đồ phân bố lượt báo cáo theo tỉnh/thành; lọc theo thời gian/kịch bản/nhóm đối tượng; chọn tỉnh để xem thống kê và campaign liên quan.

**Điểm nối từ Phân tích:** người dùng tự nguyện đóng góp báo cáo đã ẩn danh → hệ thống kiểm tra điều kiện dữ liệu → đưa vào pipeline tổng hợp/kiểm duyệt → cập nhật dashboard/bản đồ nếu đủ điều kiện công khai.

### 3.5. Quyền riêng tư trong flow đóng góp

- Đóng góp là tùy chọn; từ chối không ảnh hưởng kết quả phân tích cá nhân.
- Một report có thể có nhiều evidence; không coi mỗi ảnh là một sự việc riêng.
- Chỉ hỏi tỉnh/thành liên quan đến nơi người dùng nhận nội dung/bị nhắm tới nếu thật sự cần; không hỏi vị trí hiện tại.
- MVP không thu GPS, địa chỉ chính xác, tên trường hoặc phường/xã.
- Che thông tin cá nhân/định danh trước khi dùng cho thống kê hoặc hiển thị ví dụ.
- Chỉ hiển thị thống kê khu vực/nhóm khi đạt tối thiểu **5 người báo cáo khác nhau**; nếu chưa đủ thì ẩn hoặc gộp cấp thống kê.
- Chỉ campaign/cảnh báo đã được duyệt mới được công khai.
- Mọi số liệu cần nêu rõ khoảng thời gian và dùng cách diễn đạt “hệ thống ghi nhận lượt báo cáo”.

---

## 4. Technical Stack

### 4.1. Stack đề xuất

| Lớp | Công nghệ | Vai trò |
|---|---|---|
| Frontend | React + TypeScript + Vite | SPA, điều hướng và giao diện |
| UI | Tailwind CSS + shadcn/ui | Component, styling nhất quán |
| Map | Leaflet + React-Leaflet + MapTiler tiles | Bản đồ tỉnh/thành |
| Charts | Recharts | Timeline, biểu đồ campaign |
| Backend API | Python + FastAPI + Pydantic | REST API, validation, điều phối AI pipeline |
| Primary DB | Supabase PostgreSQL | Reports, evidence metadata, entities, campaigns, alerts |
| File storage | Supabase Storage (private bucket) | Lưu ảnh gốc, signed URL có thời hạn |
| Vector search | pgvector trên Supabase (ưu tiên MVP) hoặc Qdrant Cloud | Tìm campaign tương đồng |
| Vision/LLM | Gemini Flash hoặc GPT multimodal mini (benchmark trước) | OCR/Vision, structured extraction, phân tích, Assistant |
| Embedding | BGE-M3 hoặc embedding đa ngôn ngữ tương đương | Vector hóa mô tả kịch bản |
| OCR fallback | PaddleOCR (nếu cần) | Dự phòng OCR |
| Deployment | Vercel (frontend) + Python hosting (backend) | Triển khai demo có thể truy cập từ xa |

### 4.2. Quyết định kỹ thuật cho MVP

- Bắt đầu với **Supabase PostgreSQL + pgvector** để giảm số dịch vụ phải vận hành. Chỉ tách Qdrant nếu có lý do hiệu năng/quản trị rõ ràng.
- Chưa cần LangChain/LangGraph, Redis, Kafka, Kubernetes hoặc fine-tuning ở giai đoạn đầu.
- Benchmark Vision/LLM trên một tập ảnh và văn bản tiếng Việt đại diện trước khi chốt nhà cung cấp.
- Chốt taxonomy `scenario_family`, JSON schema đầu ra và API contract trước khi hai nhánh code song song.
- Dùng dữ liệu demo có nhãn rõ; không trình bày dữ liệu mẫu như báo cáo thật.

### 4.3. Kiến trúc tổng thể

```text
React + TypeScript (Vercel)
          │ REST API
          ▼
FastAPI (Python)
          │
          ├── Supabase PostgreSQL
          │      ├── Reports / Evidences
          │      ├── Extracted entities / Blocklist
          │      ├── Campaigns / Alerts
          │      └── pgvector embeddings
          │
          ├── Supabase Storage (private)
          │
          └── AI Pipeline
                 ├── Vision / OCR
                 ├── Structured Extraction
                 ├── Entity Lookup
                 ├── Embedding & Campaign Matching
                 └── AI Assistant
          │
          ▼
Dashboard / Analysis Result / Blocklist / Knowledge / Leaflet Map
```

### 4.4. Pipeline Phân tích

| Giai đoạn | Thành phần | Công việc |
|---|---|---|
| Ingest | FastAPI + Supabase Storage | Nhận text/ảnh, tạo `report_id`, `evidence_id`, lưu file private |
| Preprocess | AI service | OCR/Vision từng ảnh, trích text, chuẩn hóa, loại trùng, che PII |
| Extract | LLM structured output + Pydantic | Trích `scenario_family`, summary, target audience, requested actions, psych tactics, urgency, suspicious spans, entities, confidence |
| Lookup | PostgreSQL | Đối chiếu URL, phone, bank account đã chuẩn hóa |
| Match | Embedding + pgvector | So khớp campaign cùng scenario family, kết hợp entity overlap |
| Decide | Business rules | Trả `known_campaign`, `known_campaign_variant`, `novel_candidate`, `insufficient_evidence` |
| Respond | FastAPI | Trả kết quả có cấu trúc, bằng chứng, khuyến nghị và context |
| Contribute | Consent + DB | Chỉ đưa vào pipeline cộng đồng khi người dùng đồng ý |

### 4.5. Data model tối thiểu

| Bảng | Vai trò |
|---|---|
| `reports` | Một sự việc người dùng gửi; trạng thái phân tích, consent, metadata tùy chọn |
| `evidences` | Ảnh/text thuộc report; loại, đường dẫn private, thứ tự, metadata |
| `extracted_entities` | Entity đã chuẩn hóa/che phù hợp: URL, domain, phone, bank account |
| `campaigns` | Nhóm report có liên quan; scenario family, summary, trạng thái |
| `campaign_reports` | Quan hệ report–campaign, similarity và căn cứ |
| `campaign_embeddings` | Vector và metadata embedding nếu cần lưu riêng |
| `blocklist_entities` | Entity tra cứu nhanh, nguồn báo cáo, trạng thái xác minh |
| `alerts` | Cảnh báo công khai đã được duyệt |
| `chat_sessions` / `chat_messages` | Hội thoại Assistant gắn với report/campaign |

**Phân biệt:** Report = sự việc được gửi; Campaign = nhóm report có liên quan; Alert = cảnh báo đã duyệt để công khai.

### 4.6. API contract gợi ý

| Method | Endpoint | Mục đích |
|---|---|---|
| POST | `/api/reports/analyze` | Gửi text/metadata và danh sách evidence |
| GET | `/api/reports/{report_id}` | Lấy kết quả phân tích |
| POST | `/api/reports/{report_id}/contribute` | Ghi nhận consent và metadata đóng góp |
| POST | `/api/assistant/chat` | Chat theo context report/campaign |
| GET | `/api/blocklist/lookup?type=&value=` | Tra cứu URL/phone/bank account |
| GET | `/api/outbreaks` | Danh sách campaign/cảnh báo công khai |
| GET | `/api/outbreaks/map?period=7d&scenario=&group=` | Thống kê bản đồ đã tổng hợp |
| GET | `/api/outbreaks/regions/{code}` | Thống kê tỉnh/thành |
| GET | `/api/outbreaks/regions/{code}/campaigns` | Campaign liên quan khu vực |
| GET | `/api/outbreaks/campaigns/{id}` | Chi tiết campaign |
| GET | `/api/knowledge/topics` | Danh mục kiến thức |
| GET | `/api/knowledge/topics/{slug}` | Nội dung chủ đề |

Tên field và schema request/response cần được chốt trong API contract riêng trước khi tích hợp.

### 4.7. Bảo mật và độ tin cậy

- API key LLM/embedding chỉ đặt ở backend; không đưa secret vào frontend.
- Ảnh gốc ở private bucket; dùng signed URL hết hạn và có retention/deletion policy.
- Không log nội dung chưa che PII.
- Xem nội dung upload là dữ liệu không tin cậy; phòng prompt injection, không để nội dung điều khiển system/tool.
- Cân nhắc điều khoản xử lý dữ liệu của nhà cung cấp AI trước khi gửi dữ liệu người dùng.
- Không tự động mở URL đầu vào; nếu triển khai phân tích URL sau này phải dùng sandbox và SSRF protection.
- Mọi cảnh báo công khai phải có bằng chứng, thời gian, trạng thái duyệt và cơ chế sửa/thu hồi.
- MapTiler key phía frontend phải là public/restricted key, giới hạn domain/quota.

---

## 5. Phạm vi MVP theo mức ưu tiên

| Mức | Phạm vi | Tiêu chí hoàn thành |
|---|---|---|
| **P0 — Bắt buộc** | Phân tích text/ảnh; nhiều ảnh cùng incident; kết quả có cấu trúc; exact blocklist lookup; tab Ổ dịch dạng danh sách + chi tiết; đóng góp tự nguyện; dữ liệu mẫu có nhãn | Demo end-to-end chạy ổn định, có thể kiểm thử trực tiếp |
| **P1 — Nên có** | Bản đồ tỉnh/thành; lọc thời gian/kịch bản; thư viện kiến thức hoàn chỉnh; Assistant theo context; so sánh variant tốt hơn | Hoàn thiện nếu P0 đã ổn định và còn thời gian |
| **P2 — Để sau** | Video/audio, ASR + frame extraction; bản đồ quận/phường; dự đoán điểm nóng; fine-tuning; clustering nâng cao; dashboard chuyên sâu | Không triển khai trước hạn nếu gây rủi ro cho P0 |

**Chiến lược:** làm một vertical slice hoàn chỉnh trước: nhập text/ảnh → phân tích → kết quả có bằng chứng → tra cứu entity → Assistant. Sau đó mới mở rộng Ổ dịch/bản đồ.

---

## 6. Phân chia công việc cho đội 2 người

> Phân công dưới đây đề xuất theo định hướng một thành viên phụ trách AI/Data và backend pipeline, thành viên còn lại phụ trách frontend và tích hợp trải nghiệm. Hai người cùng review, test và chịu trách nhiệm với sản phẩm cuối.

### 6.1. Thành viên A — AI/Data & Backend (Thắng)

**Vai trò chính:** xây dựng năng lực phân tích cốt lõi, dữ liệu và API backend.

| Module | Công việc | Đầu ra bàn giao |
|---|---|---|
| Backend foundation | Khởi tạo FastAPI, cấu hình env, CORS, Pydantic schemas, error handling | Backend chạy local, cấu trúc project |
| Database | Thiết kế Supabase schema, migration/SQL, index, seed data | DB schema + dữ liệu mẫu |
| Evidence ingest | API nhận text/ảnh, tạo report/evidence, lưu private storage | Endpoint phân tích nhận được input |
| OCR/Vision | Tích hợp provider, trích text từ ảnh; fallback nếu đủ thời gian | OCR output theo từng evidence |
| Structured extraction | Thiết kế prompt/schema JSON; trích scenario, entities, tactics, suspicious spans, confidence | JSON kết quả có validation |
| Entity lookup | Chuẩn hóa URL/domain/phone/bank account, exact lookup | API Blocklist |
| Campaign matching | Embedding + pgvector; so khớp theo scenario family, entity overlap | Kết quả campaign match |
| Decision rules | Ánh xạ bốn trạng thái; xử lý thiếu bằng chứng và variant | Output thống nhất cho frontend |
| Contribution/privacy | Consent, ẩn danh PII, quy tắc ngưỡng dữ liệu | API đóng góp và dữ liệu an toàn |
| Assistant backend | API chat có context report/campaign, giới hạn câu trả lời theo bằng chứng | Endpoint Assistant |
| Documentation | API contract, data dictionary, README kỹ thuật, nguồn dữ liệu/giấy phép | Tài liệu bàn giao backend |

**Ưu tiên cá nhân:** P0 trước; không sa đà fine-tuning hoặc xây model phức tạp. Điểm mạnh cần thể hiện trong CV là pipeline AI có cấu trúc, retrieval/matching, xử lý dữ liệu và đánh giá kết quả.

### 6.2. Thành viên B — Frontend & Product Integration

**Vai trò chính:** xây dựng giao diện, điều hướng, trải nghiệm và tích hợp API.

| Module | Công việc | Đầu ra bàn giao |
|---|---|---|
| Frontend foundation | React + TS + Vite, Tailwind, shadcn/ui, routing, layout | Web app chạy local |
| Global navigation | Trang chủ, tab Phân tích / Tra cứu / Ổ dịch | Điều hướng ba khu vực |
| Analysis UI | Nhập text, upload nhiều ảnh, preview, sắp xếp/xóa, loading/error | Flow gửi phân tích hoàn chỉnh |
| Result UI | Hiển thị trạng thái, mức cảnh báo, bằng chứng, giải thích, khuyến nghị | Màn hình kết quả |
| Assistant UI | Khung chat, câu hỏi tiếp nối, loading và error states | Chat UI kết nối API |
| Blocklist UI | Chọn loại entity, validate input, hiển thị ba trạng thái kết quả | Flow Tra cứu |
| Outbreak UI | Dashboard, danh sách campaign, bộ lọc, chi tiết và timeline | Flow Ổ dịch |
| Knowledge UI | Danh sách chủ đề, trang nội dung, CTA sang Phân tích | Thư viện kiến thức |
| Map UI | Leaflet map, tỉnh/thành, legend, bộ lọc, panel thống kê | Bản đồ nếu P0 đã ổn định |
| Integration | Kết nối API, xử lý lỗi, empty/loading states, responsive | Frontend tích hợp |
| Demo assets | Chuẩn bị kịch bản demo, ảnh/text mẫu đã được phép sử dụng | Bộ dữ liệu demo và luồng trình diễn |

### 6.3. Công việc chung

| Hạng mục | Người phối hợp | Kết quả |
|---|---|---|
| Đọc đề thi/FAQ, chốt phạm vi | Cả hai | Checklist yêu cầu chính thức |
| Chốt JSON schema và API contract | A chủ trì, B review | Contract thống nhất |
| Chọn LLM/Vision provider | A thử nghiệm, B cung cấp case UI | Quyết định provider |
| Thiết kế kịch bản demo | Cả hai | Demo 3–5 phút |
| Test end-to-end | Cả hai | Bug list và bản ổn định |
| README, slide, video | A: kỹ thuật/dữ liệu; B: sản phẩm/UX; cả hai review | Bộ hồ sơ nộp |
| Pitch và Q&A | Cả hai | Mỗi người nắm được toàn bộ kiến trúc |

### 6.4. Ranh giới trách nhiệm và cách phối hợp

- A không tự ý đổi response schema sau khi B đã tích hợp; mọi thay đổi phải cập nhật API contract.
- B không hard-code dữ liệu kết quả giả trong luồng chính. Nếu dùng mock trong lúc chờ backend, phải tách rõ mock và thay bằng API thật trước khi demo.
- A cung cấp endpoint, request/response mẫu và dữ liệu seed sớm; B tích hợp bằng mock contract trước, sau đó chuyển sang API thật.
- Cả hai review PR của nhau ở các phần ảnh hưởng schema, bảo mật hoặc luồng chính.
- Mỗi module có Definition of Done: chạy được, có trạng thái lỗi/loading/empty phù hợp, có dữ liệu test và được người còn lại kiểm tra.

---

## 7. Kế hoạch triển khai đến hạn nộp

**Thời gian thực tế còn lại tính từ 26/11 đến hạn nộp 03/12 rất ngắn.** Vì vậy cần giới hạn scope, tích hợp sớm và dành thời gian cố định cho kiểm thử/hồ sơ.

| Ngày | Thành viên A — AI/Backend | Thành viên B — Frontend | Mốc chung |
|---|---|---|---|
| 26/11 | Chốt schema DB, API, thử provider Vision/LLM | Khởi tạo app, layout, routing, UI skeleton | Chốt P0, repo, quy ước Git |
| 27/11 | API ingest + schema output + seed data | Analysis input/upload + preview; Blocklist form | Gửi câu hỏi BTC trước hạn nếu cần |
| 28/11 | OCR/Vision + structured extraction | Kết nối API Analysis, loading/error | Demo được luồng nhập → kết quả sơ bộ |
| 29/11 | Entity lookup + decision rules | Result screen + Blocklist result | Chạy được hai flow cốt lõi |
| 30/11 | Campaign matching + dữ liệu campaign | Outbreak list/detail cơ bản | Tích hợp end-to-end |
| 01/12 | Contribution/privacy + Assistant API nếu kịp | Assistant UI + Outbreak UI | Feature freeze P0 |
| 02/12 | Fix backend, deploy, README kỹ thuật | Fix UI, responsive, quay video/slide nháp | Test toàn bộ, đóng băng tính năng |
| 03/12 | Hỗ trợ bugfix, xác nhận API/deployment | Kiểm tra giao diện và bộ nộp | Nộp sớm; không chờ sát 23:59:59 |

**Quy tắc điều chỉnh:** nếu đến hết 29/11 luồng Analysis chưa chạy end-to-end, tạm dừng Map/Knowledge nâng cao để dồn lực hoàn thành P0.

---

## 8. Quy ước tích hợp và quản lý mã nguồn

### 8.1. Cấu trúc repository gợi ý

```text
aegiscam/
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── services/
│   │   ├── hooks/
│   │   └── types/
│   └── README.md
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── schemas/
│   │   ├── models/
│   │   ├── services/
│   │   │   ├── vision/
│   │   │   ├── extraction/
│   │   │   ├── matching/
│   │   │   └── assistant/
│   │   └── main.py
│   ├── sql/
│   └── requirements.txt
├── data/
│   └── sample/              # Chỉ chứa dữ liệu được phép dùng, đã gắn nhãn
├── docs/
│   ├── API_CONTRACT.md
│   ├── DATA_DICTIONARY.md
│   └── DEMO_SCRIPT.md
├── README.md
└── .gitignore
```

### 8.2. Git workflow tối giản

- `main`: bản ổn định có thể demo.
- `dev`: nhánh tích hợp.
- `feature/<module>`: nhánh theo chức năng.
- Commit ngắn gọn, mô tả đúng thay đổi.
- Không commit `.env`, API key, ảnh người dùng thật hoặc dữ liệu nhạy cảm.
- Chỉ merge vào `dev` sau khi module chạy được; merge `dev` → `main` khi đã smoke test.

### 8.3. Quy ước API

Mỗi endpoint cần có:
- Request/response JSON mẫu.
- HTTP status code và format lỗi thống nhất.
- Field bắt buộc/tùy chọn, enum trạng thái.
- Ví dụ dữ liệu thành công, không tìm thấy và lỗi.
- Không trả raw PII hoặc signed URL dài hạn cho frontend.

---

## 9. Bộ dữ liệu và kịch bản kiểm thử

Cần chuẩn bị tối thiểu các nhóm case sau, dùng dữ liệu tự tạo/được phép sử dụng và gắn nhãn rõ:

| Nhóm test | Input | Kỳ vọng |
|---|---|---|
| Known campaign | Nội dung mô phỏng khớp campaign mẫu | `known_campaign`, có căn cứ |
| Campaign variant | Nội dung cùng thủ thuật nhưng khác entity/chi tiết | `known_campaign_variant`, nêu điểm giống/khác |
| Novel candidate | Kịch bản mô phỏng chưa có trong dữ liệu | `novel_candidate`, không tự công bố |
| Insufficient evidence | Ảnh mờ, text quá ngắn, thiếu ngữ cảnh | `insufficient_evidence` |
| Legitimate content | Tin nhắn/giao dịch hợp lệ mô phỏng | Không ép thành nhãn lừa đảo |
| Blocklist reported | Entity có trong dữ liệu mẫu | `reported` |
| Blocklist pending | Entity có báo cáo chờ xác minh | `pending_verification` |
| Blocklist missing | Entity không có trong DB | `no_report_found`, kèm lưu ý không đồng nghĩa an toàn |
| Multi-evidence | Nhiều ảnh cùng một incident | Một report, nhiều evidence |
| Consent declined | Người dùng từ chối đóng góp | Vẫn trả kết quả cá nhân, không đưa vào pipeline cộng đồng |

---

## 10. Checklist trước khi nộp

### Sản phẩm
- [ ] Trang chủ và điều hướng ba khu vực hoạt động.
- [ ] Phân tích text/ảnh chạy end-to-end.
- [ ] Nhiều ảnh thuộc cùng một report.
- [ ] Kết quả có trạng thái, giải thích, bằng chứng và khuyến nghị.
- [ ] Tra cứu Blocklist có đủ ba trạng thái.
- [ ] Ổ dịch có danh sách và chi tiết campaign.
- [ ] Đóng góp dữ liệu có consent rõ ràng.
- [ ] Không công khai `novel_candidate` tự động.
- [ ] Dữ liệu demo gắn nhãn “Dữ liệu mẫu”.
- [ ] Loading, empty, error states không bị bỏ trống.
- [ ] Link demo và API hoạt động ổn định.

### AI/Data
- [ ] JSON output được validate bằng Pydantic.
- [ ] Có test known / variant / novel / insufficient / legitimate.
- [ ] Không dùng similarity thấp làm bằng chứng duy nhất để kết luận lừa đảo mới.
- [ ] Blocklist exact lookup không gọi LLM.
- [ ] Có che PII trước khi dùng cho thống kê/hiển thị.
- [ ] Có mô tả giới hạn và sai số của AI.

### Bảo mật và tuân thủ
- [ ] Không lộ API key/secret.
- [ ] Ảnh gốc lưu private.
- [ ] README ghi nguồn, giấy phép, phạm vi sử dụng dữ liệu.
- [ ] README khai báo tài sản có sẵn và công cụ AI nếu được yêu cầu.
- [ ] Không dùng dữ liệu cá nhân thật nếu không có căn cứ cho phép.
- [ ] Không còn dữ liệu nhạy cảm trong log/repository.

### Hồ sơ dự thi
- [ ] Mã nguồn theo đúng yêu cầu đề.
- [ ] README hướng dẫn cài đặt/chạy, kiến trúc, dữ liệu và tài sản có sẵn.
- [ ] Slide thuyết trình.
- [ ] Video demo nếu đề yêu cầu.
- [ ] Link demo được kiểm tra từ thiết bị/tài khoản khác.
- [ ] Trưởng nhóm xác nhận đã tải lên đúng phiên bản cuối.
- [ ] Nộp trước 23:59:59 ngày 03/12/2026.

---

## 11. Kịch bản demo đề xuất

1. **Mở đầu:** giới thiệu vấn đề người dùng thường gặp khi nhận tin nhắn/link/cuộc gọi đáng ngờ.
2. **Phân tích:** dán nội dung và tải lên 2–3 ảnh cùng một cuộc hội thoại; cho thấy hệ thống hợp nhất bằng chứng.
3. **Giải thích AI:** trình bày dấu hiệu đáng ngờ, hành động bị yêu cầu, thủ thuật tâm lý và các đoạn bằng chứng hỗ trợ.
4. **Đối chiếu:** cho thấy kết quả known/variant/novel/insufficient dựa trên dữ liệu mẫu.
5. **Tra cứu:** kiểm tra một số điện thoại hoặc domain trong Blocklist.
6. **Ổ dịch:** mở campaign liên quan, timeline và thống kê cộng đồng.
7. **Quyền riêng tư:** minh họa người dùng có thể từ chối đóng góp mà vẫn nhận kết quả phân tích; dữ liệu chỉ được dùng cho cộng đồng khi có consent và qua điều kiện xử lý.
8. **Kết:** nhấn mạnh AI hỗ trợ nhận diện và xác minh, không thay thế kết luận của con người.

---

## 12. Các quyết định còn cần chốt

- [ ] Nhà cung cấp Vision/LLM cuối cùng sau benchmark.
- [ ] Dùng pgvector trong Supabase cho MVP; chỉ đổi sang Qdrant nếu có lý do.
- [ ] Taxonomy `scenario_family` và schema JSON.
- [ ] Ngưỡng matching được đánh giá bằng validation set, không coi ngưỡng ví dụ là chân lý.
- [ ] Nguồn GeoJSON tỉnh/thành và giấy phép/attribution.
- [ ] Request/response API chính thức.
- [ ] Bộ dữ liệu mẫu và nhãn cho từng kịch bản.
- [ ] Phạm vi chính thức sau khi đối chiếu đề thi/FAQ MoMo.

---

## 13. Tài liệu tham chiếu

- `AegiScam_User_Flow_Technical_Stack_Handoff_v1.0.docx` — định vị, user flow, technical stack, kiến trúc, API, data model, bảo mật và ưu tiên MVP.
- `the-le-cuoc-thi.pdf` — thể lệ MoMo Tech Contest 2026, gồm điều kiện tham gia, lịch trình, yêu cầu nộp bài, tiêu chí chấm, giải thưởng và sở hữu trí tuệ.
- Các sơ đồ user flow đính kèm trong handoff 1.1 — luồng Ổ dịch/Bản đồ ổ dịch, luồng Phân tích, luồng Tra cứu Blocklist và luồng xử lý phân tích bằng chứng.

**Lưu ý phiên bản:** Tài liệu này tổng hợp trạng thái handoff tại ngày 26/11/2026. Khi đề thi/FAQ có yêu cầu cụ thể hơn về công nghệ, dữ liệu, định dạng nộp hoặc giới hạn sản phẩm, cập nhật kế hoạch theo tài liệu chính thức của BTC.
