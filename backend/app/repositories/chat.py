"""Repository lịch sử trợ lý trên Postgres (T-12). Cài Protocol `ChatStore` của interfaces.py.

Phiên (`chat_sessions`) được tạo khi lưu tin nhắn đầu tiên. Mỗi phiên gắn với đúng một phạm vi:
báo cáo hoặc campaign. Ghi vào phiên đã gắn phạm vi khác bị từ chối bằng `ChatSessionScopeError`,
để lịch sử của báo cáo này không lẫn vào báo cáo khác. Mọi giá trị đi vào SQL qua tham số.
Kết nối đồng bộ chạy trong thread, cùng lý do với reports.py.
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import Callable
from typing import Any, Protocol, TypeVar

from app.schemas.assistant import ChatMessage

T = TypeVar("T")

# Phiên mới được tạo. Phiên đã có thì chỉ giữ lại khi phạm vi khớp. Không khớp: không trả dòng.
_SESSION_SQL = """
INSERT INTO chat_sessions (id, report_id, campaign_id)
VALUES (%s, %s, %s)
ON CONFLICT (id) DO UPDATE SET id = chat_sessions.id
WHERE chat_sessions.report_id IS NOT DISTINCT FROM EXCLUDED.report_id
  AND chat_sessions.campaign_id IS NOT DISTINCT FROM EXCLUDED.campaign_id
RETURNING id
"""

_MESSAGE_SQL = "INSERT INTO chat_messages (session_id, role, content) VALUES (%s, %s, %s)"

# Lấy `limit` tin mới nhất, rồi sắp lại tăng dần để đọc đúng thứ tự hội thoại.
_HISTORY_SQL = """
SELECT role, content FROM (
    SELECT role, content, created_at
    FROM chat_messages
    WHERE session_id = %s
    ORDER BY created_at DESC
    LIMIT %s
) AS recent
ORDER BY created_at ASC
"""


class ChatSessionScopeError(Exception):
    """Phiên đã tồn tại nhưng gắn với báo cáo hoặc campaign khác."""


class _Connection(Protocol):
    def execute(self, query: str, params: Any = None) -> Any: ...


class ConnectionPool(Protocol):
    """Tập con của psycopg_pool.ConnectionPool: `connection()` là context manager có commit."""

    def connection(self) -> Any: ...


def _parse_uuid(value: str) -> str | None:
    try:
        return str(uuid.UUID(value))
    except (ValueError, TypeError, AttributeError):
        return None


def _require_uuid(value: str, field: str) -> str:
    parsed = _parse_uuid(value)
    if parsed is None:
        raise ValueError(f"{field} không phải UUID")
    return parsed


class PgChatStore:
    """Cài `ChatStore` trên pool psycopg đồng bộ, chạy trong thread."""

    def __init__(self, pool: ConnectionPool) -> None:
        self._pool = pool

    async def _run(self, job: Callable[[_Connection], T]) -> T:
        def _in_thread() -> T:
            with self._pool.connection() as conn:
                return job(conn)

        return await asyncio.to_thread(_in_thread)

    async def load_history(self, session_id: str, limit: int) -> list[ChatMessage]:
        """Trả tối đa `limit` tin nhắn mới nhất của phiên, theo thứ tự thời gian tăng dần.
        Session_id không phải UUID thì trả danh sách rỗng và không truy vấn DB."""
        if limit < 1:
            raise ValueError("limit phải lớn hơn 0")
        sid = _parse_uuid(session_id)
        if sid is None:
            return []

        def job(conn: _Connection) -> list[tuple[Any, ...]]:
            return conn.execute(_HISTORY_SQL, (sid, limit)).fetchall()

        rows = await self._run(job)
        return [ChatMessage(role=row[0], content=row[1]) for row in rows]

    async def save_message(
        self,
        session_id: str,
        report_id: str | None,
        campaign_id: str | None,
        message: ChatMessage,
    ) -> None:
        """Ghi một tin nhắn vào phiên. Tạo phiên nếu chưa có. Hai lệnh chạy trong một transaction.
        Ném `ChatSessionScopeError` nếu phiên đã gắn với phạm vi khác.
        Khóa ngoại: `report_id` và `campaign_id` phải tồn tại, nếu không DB sẽ báo lỗi."""
        sid = _require_uuid(session_id, "session_id")
        rid = _require_uuid(report_id, "report_id") if report_id is not None else None

        def job(conn: _Connection) -> None:
            row = conn.execute(_SESSION_SQL, (sid, rid, campaign_id)).fetchone()
            if row is None:
                raise ChatSessionScopeError("phiên không thuộc báo cáo hoặc campaign này")
            conn.execute(_MESSAGE_SQL, (sid, message.role, message.content))

        await self._run(job)
