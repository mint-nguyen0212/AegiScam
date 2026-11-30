"""Xóa report đã hết hạn (30 ngày) và ảnh bằng chứng tương ứng.

Cách dùng (cwd là thư mục repo):
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\purge_expired.py --dry-run
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\purge_expired.py

--dry-run chỉ đếm lô đầu tiên, không xóa. Không in đường dẫn file hay nội dung báo cáo.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from datetime import UTC, datetime
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")


async def _run(dry_run: bool, batch_size: int) -> int:
    from supabase import create_client

    from app.core.config import Settings
    from app.core.db import get_sync_pool
    from app.repositories.reports import PgReportRepository
    from app.services.retention import purge_expired_reports
    from app.services.storage import EvidenceStorage

    settings = Settings()
    if settings.DATABASE_URL is None or not settings.SUPABASE_URL:
        print("Thiếu DATABASE_URL hoặc SUPABASE_URL trong backend/.env", file=sys.stderr)
        return 2
    if settings.SUPABASE_SERVICE_ROLE_KEY is None:
        print("Thiếu SUPABASE_SERVICE_ROLE_KEY trong backend/.env", file=sys.stderr)
        return 2

    store = PgReportRepository(get_sync_pool(settings.DATABASE_URL.get_secret_value()))
    client = create_client(
        settings.SUPABASE_URL, settings.SUPABASE_SERVICE_ROLE_KEY.get_secret_value()
    )
    storage = EvidenceStorage(
        client, settings.SUPABASE_STORAGE_BUCKET, settings.SIGNED_URL_TTL_SECONDS
    )

    result = await purge_expired_reports(
        store,
        storage,
        now=datetime.now(UTC),
        batch_size=batch_size,
        dry_run=dry_run,
    )
    if result.dry_run:
        print(f"[dry-run] Lô đầu: {result.reports} report, {result.files} file. Không xóa gì.")
    else:
        print(f"Đã xóa {result.reports} report và {result.files} file bằng chứng.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Xóa report và ảnh hết hạn.")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--batch-size", type=int, default=100)
    args = parser.parse_args(argv)
    return asyncio.run(_run(args.dry_run, args.batch_size))


if __name__ == "__main__":
    raise SystemExit(main())
