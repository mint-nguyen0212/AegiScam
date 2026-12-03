# Lambda proxy `aegis-bedrock-proxy`

Chuyển lời gọi Bedrock Converse từ backend Render tới Amazon Bedrock. Render không có khóa AWS,
nên mọi lời gọi Bedrock đi qua Lambda Function URL này (kiro.md §12).

Mã nguồn: `handler.py`. Phía client: `backend/app/ai/providers/bedrock_proxy.py`.

Trạng thái: mã đã viết và test offline bằng Stubber. **Lambda chưa được tạo.** Việc tạo tài nguyên
cần người dùng duyệt và làm thủ công (mục Triển khai bên dưới).

## Hợp đồng HTTP

`POST <Function URL>`, `content-type: application/json`, header `x-aegis-key: <AEGIS_KEY>`.

Thao tác `extract_json`:

```json
{
  "operation": "extract_json",
  "system": "…",
  "text": "…|null",
  "images": [{"mime": "image/jpeg", "data": "<base64>"}],
  "schema": {"…": "JSON schema của Pydantic model"}
}
```

Thao tác `chat`:

```json
{
  "operation": "chat",
  "system": "…",
  "messages": [{"role": "user", "content": "…"}]
}
```

Phản hồi thành công: `200 {"result": …}`. `result` là object khi extract, là chuỗi khi chat.

| HTTP | Ý nghĩa | Backend xử lý |
|---|---|---|
| 401 | Khóa `x-aegis-key` sai | `ProviderConfigError`, không chuyển dự phòng |
| 400, 403, 404, 405, 413 | Yêu cầu sai hoặc vượt giới hạn | `ProviderConfigError` |
| 422 | Bedrock không trả kết quả đúng schema, hoặc `ValidationException` | `ProviderBadOutput` |
| 429 | Bedrock bị throttle | `ProviderThrottled` |
| 502, 503 | Bedrock lỗi hoặc `AccessDeniedException` (kể cả đang chờ xác minh tài khoản) | `ProviderUnavailable`, chuyển dự phòng |
| 504 | Bedrock quá thời gian | `ProviderTimeout` |

Lambda không bao giờ trả body lỗi chứa nội dung đầu vào. Lambda cũng không log body.

## Biến môi trường

| Tên | Bắt buộc | Ghi chú |
|---|---|---|
| `AEGIS_KEY` | Có | Chuỗi ngẫu nhiên dài. Phải trùng `BEDROCK_PROXY_SECRET` trên Render. Lưu ở trình quản lý mật khẩu. |
| `BEDROCK_VISION_MODEL_ID` | Có | `apac.amazon.nova-lite-v1:0` |
| `BEDROCK_TEXT_MODEL_ID` | Có | `apac.amazon.nova-lite-v1:0` |
| `BEDROCK_GUARDRAIL_ID`, `BEDROCK_GUARDRAIL_VERSION` | Không | Bật khi cả hai có giá trị. Guardrail chỉ bật bộ lọc prompt-attack cho đầu vào, không bật mask PII (kiro.md §12). |
| `AWS_REGION` | Không đặt tay | Lambda tự đặt. Lambda không cho sửa biến này. kiro.md §15 liệt kê nhầm nó là biến cấu hình. |

## Triển khai (`[HUMAN]`)

Việc này làm bằng người dùng trong AWS CloudShell hoặc Console, region `ap-southeast-1`.
Không tạo IAM user, access key, hay role mới (sandbox không cho phép).

1. Tạo function `aegis-bedrock-proxy`, runtime Python 3.12. Khi chọn execution role, chọn
   **Use an existing role** và chọn `hackathon-bedrock-lambda`.
2. Tải `handler.py` lên với handler `handler.handler`. Bộ nhớ 512 MB, timeout 60 giây.
3. Đặt các biến môi trường trong bảng trên.
4. Không cấu hình reserved concurrency. Account sandbox chỉ có unreserved 10, và AWS yêu cầu unreserved tối thiểu 100 khi có reserved (K1 trong `docs/AI_DESIGN.md`). Giới hạn đồng thời 2 nằm trong backend.
5. Bật Function URL với auth type `NONE` và **không** bật CORS. Khóa `x-aegis-key` là lớp bảo vệ duy nhất.
6. Đặt log group retention 7 ngày.
7. Trên Render, đặt `BEDROCK_PROXY_URL` là Function URL và `BEDROCK_PROXY_SECRET` trùng `AEGIS_KEY`.
8. Chạy `python eval/bedrock_smoke.py --provider bedrock` từ `backend`.

Nếu lượt gọi bất thường, thực hiện theo thứ tự:

1. Đặt `ai_controls.bedrock_enabled = false` trong Supabase. Backend ngừng gọi Lambda ngay, không cần redeploy. Bảng này do T-04 tạo, nên bước này chỉ dùng được sau khi T-04 xong.
2. Đổi `AEGIS_KEY` trên Lambda. Mọi lượt gọi sau đó nhận 401 và không tốn tiền Bedrock. Khi khôi phục, đổi `BEDROCK_PROXY_SECRET` trên Render và redeploy Render.
3. Nếu cần chặn hoàn toàn, xóa Function URL.

## Kiểm tra nhanh sau khi triển khai

```powershell
# Sai khóa phải trả 401 và không gọi Bedrock
curl.exe -s -o NUL -w "%{http_code}" -X POST "<FUNCTION_URL>" -H "x-aegis-key: sai" -d "{}"
```

Nếu mã `401` xuất hiện trong log CloudWatch, không có dòng `converse` nào cho lượt đó.

## Lưu ý về giới hạn

- Không có trần chi phí ở phía AWS, vì không dùng reserved concurrency (K1). Trần là bộ đếm ngày ở backend và cờ `bedrock_enabled`. Khóa `x-aegis-key` là lớp bảo vệ duy nhất ở Lambda.
- Function URL đồng bộ nhận tối đa 6 MB mỗi payload. Backend phải nén và resize ảnh trước khi gửi
  (B-08). Ảnh gốc 5 MB mỗi ảnh, 6 ảnh, không gửi trực tiếp được.
- Bedrock có thể trả `AccessDeniedException` kèm thông báo "account is currently being verified"
  ở lần gọi đầu. Theo hướng dẫn BTC, chờ rồi thử lại, không coi là bị từ chối vĩnh viễn.
