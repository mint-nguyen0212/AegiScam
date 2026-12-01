"""PgChatStore với kết nối giả: thứ tự và giới hạn lịch sử, tạo phiên, phạm vi phiên.

Không kết nối Postgres thật. Thứ tự và giới hạn được kiểm tra qua cấu trúc câu SQL, vì fake không
thực thi SQL. Kết quả thật cần chạy tay ở mục integration trên DB có migration.
"""

from __future__ import annotations

from contextlib import contextmanager
from typing import Any

import pytest

from app.core.config import Settings
from app.core.deps import get_chat_store
from app.core.errors import AppError
from app.repositories.chat import ChatSessionScopeError, PgChatStore
from app.schemas.assistant import ChatMessage

SESSION_ID = "9d2f4a6e-3b1c-4e8a-9f70-2c5d8b1e6a43"
REPORT_ID = "5f0c8e2d-1b6a-4d97-8e34-9a2c7d6b0f15"
CAMPAIGN_ID = "fake-recruitment-demo"
DATABASE_URL = "postgresql://u:p@localhost:5432/db"


class _Cursor:
    def __init__(self, rows: list[tuple[Any, ...]]) -> None:
        self._rows = rows

    def fetchone(self) -> tuple[Any, ...] | None:
        return self._rows[0] if self._rows else None

    def fetchall(self) -> list[tuple[Any, ...]]:
        return list(self._rows)


class FakeConn:
    """Trả kết quả theo mẫu có trong câu SQL. Nếu kết quả là exception thì ném ra."""

    def __init__(self, answers: dict[str, Any] | None = None) -> None:
        self.calls: list[tuple[str, Any]] = []
        self._answers = answers or {}

    def execute(self, query: str, params: Any = None) -> _Cursor:
        self.calls.append((query, params))
        for marker, answer in self._answers.items():
            if marker in query:
                if isinstance(answer, BaseException):
                    raise answer
                return _Cursor(answer)
        return _Cursor([])


class FakePool:
    def __init__(self, conn: FakeConn) -> None:
        self.conn = conn
        self.opened = 0

    @contextmanager
    def connection(self):
        self.opened += 1
        yield self.conn


def _store(
    answers: dict[str, Any] | None = None,
) -> tuple[PgChatStore, FakeConn, FakePool]:
    conn = FakeConn(answers)
    pool = FakePool(conn)
    return PgChatStore(pool), conn, pool


async def test_load_history_maps_rows_to_chat_messages_in_query_order() -> None:
    rows = [("user", "Tin nhắn đầu tiên"), ("assistant", "Trả lời đầu tiên")]
    store, _, _ = _store({"FROM chat_messages": rows})

    history = await store.load_history(SESSION_ID, 10)

    assert history == [
        ChatMessage(role="user", content="Tin nhắn đầu tiên"),
        ChatMessage(role="assistant", content="Trả lời đầu tiên"),
    ]


async def test_load_history_takes_latest_rows_then_orders_them_ascending() -> None:
    store, conn, _ = _store()

    await store.load_history(SESSION_ID, 10)

    query, params = conn.calls[0]
    # Lấy `limit` tin mới nhất (DESC ... LIMIT) rồi sắp xếp lại tăng dần theo thời gian.
    assert "ORDER BY created_at DESC" in query
    assert "LIMIT %s" in query
    assert query.rstrip().endswith("ORDER BY created_at ASC")
    assert params == (SESSION_ID, 10)


async def test_load_history_rejects_non_positive_limit_without_db_call() -> None:
    store, conn, _ = _store()

    with pytest.raises(ValueError):
        await store.load_history(SESSION_ID, 0)

    assert conn.calls == []


async def test_load_history_returns_empty_for_invalid_session_without_db_call() -> None:
    store, conn, _ = _store()

    assert await store.load_history("not-a-uuid", 10) == []
    assert conn.calls == []


async def test_load_history_returns_empty_when_session_has_no_messages() -> None:
    store, _, _ = _store()

    assert await store.load_history(SESSION_ID, 10) == []


async def test_save_message_creates_session_then_inserts_message_in_one_transaction() -> None:
    store, conn, pool = _store({"INSERT INTO chat_sessions": [(SESSION_ID,)]})
    message = ChatMessage(role="user", content="Đây có phải lừa đảo không?")

    await store.save_message(SESSION_ID, REPORT_ID, None, message)

    assert pool.opened == 1
    (session_query, session_params), (message_query, message_params) = conn.calls
    assert "ON CONFLICT (id)" in session_query
    assert session_params == (SESSION_ID, REPORT_ID, None)
    assert message_query.strip().startswith("INSERT INTO chat_messages")
    assert message_params == (SESSION_ID, "user", "Đây có phải lừa đảo không?")


async def test_save_message_for_campaign_scope_passes_campaign_id() -> None:
    store, conn, _ = _store({"INSERT INTO chat_sessions": [(SESSION_ID,)]})

    await store.save_message(
        SESSION_ID, None, CAMPAIGN_ID, ChatMessage(role="assistant", content="Trả lời")
    )

    session_params = conn.calls[0][1]
    assert session_params == (SESSION_ID, None, CAMPAIGN_ID)
    assert conn.calls[1][1] == (SESSION_ID, "assistant", "Trả lời")


async def test_save_message_rejects_session_bound_to_other_scope() -> None:
    # Phiên đã có nhưng gắn với báo cáo khác: UPDATE của ON CONFLICT không trả dòng nào.
    store, conn, _ = _store({"INSERT INTO chat_sessions": []})

    with pytest.raises(ChatSessionScopeError):
        await store.save_message(
            SESSION_ID, REPORT_ID, None, ChatMessage(role="user", content="Xin chào")
        )

    assert all("chat_messages" not in query for query, _ in conn.calls)


async def test_save_message_rejects_invalid_ids_without_db_call() -> None:
    store, conn, _ = _store()
    message = ChatMessage(role="user", content="Xin chào")

    with pytest.raises(ValueError, match="session_id"):
        await store.save_message("not-a-uuid", REPORT_ID, None, message)
    with pytest.raises(ValueError, match="report_id"):
        await store.save_message(SESSION_ID, "x'; DROP TABLE chat_messages; --", None, message)

    assert conn.calls == []


def test_get_chat_store_is_pg_store_when_database_url_is_set(monkeypatch) -> None:
    monkeypatch.setattr("app.core.db.get_sync_pool", lambda url: object())
    monkeypatch.setattr(
        "app.core.deps.get_settings",
        lambda: Settings(_env_file=None, DATABASE_URL=DATABASE_URL),
    )

    assert isinstance(get_chat_store(), PgChatStore)


def test_get_chat_store_is_503_without_database_url(monkeypatch) -> None:
    monkeypatch.setattr(
        "app.core.deps.get_settings",
        lambda: Settings(_env_file=None, DATABASE_URL=None),
    )

    with pytest.raises(AppError) as info:
        get_chat_store()

    assert info.value.status == 503
    assert info.value.code == "service_not_configured"
