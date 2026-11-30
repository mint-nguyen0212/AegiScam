"""Bộ đếm lượt gọi Bedrock theo ngày và cờ tắt (T-04 mục 10, kiro.md §12, AI_DESIGN.md K1).

`allow_call(limit)` trả True khi được phép gọi và đã ghi nhận một lượt. Mọi trường hợp còn lại
trả False (fail-closed): limit không dương, cờ đang tắt, cờ không tồn tại, hoặc đã đủ hạn mức.
Truy vấn đều tham số hóa.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from typing import Any

from app.repositories.reports import ConnectionPool, _Connection

BEDROCK_FLAG_KEY = "bedrock_enabled"
_GMT7 = timezone(timedelta(hours=7))

_CHECK_FLAG = "SELECT enabled FROM ai_controls WHERE key = %s"

# Tăng bộ đếm nguyên tử. Không có dòng trả về nghĩa là đã đạt hạn mức.
_INCREMENT_IF_BELOW_LIMIT = """
INSERT INTO ai_usage_daily (day, calls)
VALUES (%(day)s, 1)
ON CONFLICT (day) DO UPDATE
    SET calls = ai_usage_daily.calls + 1, updated_at = now()
    WHERE ai_usage_daily.calls < %(limit)s
RETURNING calls
"""


def today_gmt7(now: datetime | None = None) -> Any:
    """Ngày hiện tại theo GMT+7. Hạn mức reset theo ngày này (AI_DESIGN.md K1)."""
    current = now or datetime.now(_GMT7)
    return current.astimezone(_GMT7).date()


class PgAiBudget:
    def __init__(self, pool: ConnectionPool) -> None:
        self._pool = pool

    async def allow_call(self, limit: int) -> bool:
        if limit <= 0:
            return False

        def job(conn: _Connection) -> bool:
            flag = conn.execute(_CHECK_FLAG, (BEDROCK_FLAG_KEY,)).fetchone()
            if flag is None or not flag[0]:
                return False
            row = conn.execute(
                _INCREMENT_IF_BELOW_LIMIT,
                {"day": today_gmt7(), "limit": limit},
            ).fetchone()
            return row is not None

        def in_thread() -> bool:
            with self._pool.connection() as conn:
                return job(conn)

        return await asyncio.to_thread(in_thread)
