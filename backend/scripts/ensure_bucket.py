"""Bảo đảm bucket bằng chứng (mặc định `evidence`) tồn tại và ở chế độ private.

Idempotent: chạy nhiều lần không đổi gì nếu bucket đã đúng. Dùng SUPABASE_SERVICE_ROLE_KEY
từ backend/.env. Không in khóa hay URL đầy đủ.

Cách dùng (cwd là thư mục repo):
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\ensure_bucket.py
"""

from __future__ import annotations

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")


def main() -> int:
    from supabase import create_client

    from app.core.config import Settings
    from app.services.storage import ensure_private_bucket

    settings = Settings()
    if not settings.SUPABASE_URL or settings.SUPABASE_SERVICE_ROLE_KEY is None:
        print(
            "Thiếu SUPABASE_URL hoặc SUPABASE_SERVICE_ROLE_KEY trong backend/.env", file=sys.stderr
        )
        return 2

    bucket = settings.SUPABASE_STORAGE_BUCKET
    client = create_client(
        settings.SUPABASE_URL, settings.SUPABASE_SERVICE_ROLE_KEY.get_secret_value()
    )
    try:
        outcome = ensure_private_bucket(client, bucket)
    except Exception as exc:
        print(f"Không đảm bảo được bucket {bucket}: {type(exc).__name__}", file=sys.stderr)
        return 1
    print(f"Bucket {bucket}: {outcome} (private)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
