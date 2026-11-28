"""Kiểm tra kết nối Postgres cho /health.

psycopg chạy đồng bộ trong thread để không phụ thuộc loại event loop. ProactorEventLoop
mặc định trên Windows không hỗ trợ psycopg async. psycopg được import trong hàm, nên app vẫn
import được khi driver chưa dùng được (ví dụ máy bị chính sách chặn DLL). Khi đó /health báo
"down" và ghi log loại lỗi. Thông điệp lỗi không được log vì có thể chứa host.
"""

import asyncio
import logging

logger = logging.getLogger("app.db")

PING_TIMEOUT_SECONDS = 3


def _select_one(database_url: str) -> bool:
    import psycopg

    with psycopg.connect(database_url, connect_timeout=PING_TIMEOUT_SECONDS) as conn:
        row = conn.execute("SELECT 1").fetchone()
    return row is not None and row[0] == 1


async def ping_database(database_url: str | None) -> bool:
    if not database_url:
        return False
    try:
        return await asyncio.to_thread(_select_one, database_url)
    except Exception as exc:
        # Health check: mọi lỗi (mạng, xác thực, thiếu driver) đều là "down". Chỉ log loại lỗi.
        logger.warning("db_ping_failed exc_type=%s", type(exc).__name__)
        return False
