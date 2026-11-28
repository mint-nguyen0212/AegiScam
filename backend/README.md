# Backend AegiScam

FastAPI, Python 3.12 (theo CI). Lệnh dưới đây chạy trong PowerShell, thư mục `backend`.

## Cài đặt lần đầu

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item ..\.env.example .env
```

Sửa `backend\.env`. Không commit file này. Khóa thật chỉ đặt ở đây, không đặt trong code.

## Chạy server

```powershell
uvicorn app.main:app --reload --port 8000
```

- `GET http://localhost:8000/health`: trả 200 khi kết nối được `DATABASE_URL`. Khi chưa có
  `DATABASE_URL` (trước T-04), trả 503 với `"db": "down"`. Đây là hành vi đúng, không phải lỗi.
- Các route `/api/*` hiện trả 501 `not_implemented`. Đây là khung, chưa có dữ liệu giả.
- Tài liệu API tương tác: `http://localhost:8000/docs`.

## Kiểm tra

```powershell
ruff check .
ruff format --check .
pytest -q -m "not bedrock and not integration"
```

Test có marker `integration` hoặc `bedrock` cần DB, Storage hoặc AWS thật. Chạy tay, không chạy trong CI.

## Xuất OpenAPI

Chạy từ thư mục gốc repo, không phải `backend`:

```powershell
python backend\scripts\export_openapi.py
```

Lệnh ghi `docs/contracts/openapi.json`. Không sửa file này bằng tay.

## Lưu ý

- Log chỉ có `request_id`, method, path, status và thời lượng. Không có body, query string hay nội dung người dùng.
- Mã lỗi và format lỗi theo `app/schemas/errors.py` (kiro.md D11).
- Router của Bro (`app/api/assistant.py`, `app/api/contribution.py`) được `main.py` tự gắn khi file tồn tại.
