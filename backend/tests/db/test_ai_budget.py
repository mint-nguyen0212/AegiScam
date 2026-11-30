"""PgAiBudget.allow_call với kết nối giả: fail-closed, ngày GMT+7, tham số hóa."""

from __future__ import annotations

from contextlib import contextmanager
from datetime import UTC, date, datetime
from typing import Any

from app.repositories.ai_budget import BEDROCK_FLAG_KEY, PgAiBudget, today_gmt7


class _Cursor:
    def __init__(self, rows: list[tuple[Any, ...]]) -> None:
        self._rows = rows

    def fetchone(self):
        return self._rows[0] if self._rows else None


class FakeConn:
    """Trả lời theo thứ tự: lần 1 là cờ, lần 2 là kết quả upsert."""

    def __init__(self, flag_rows: list[tuple[Any, ...]], upsert_rows: list[tuple[Any, ...]]):
        self.calls: list[tuple[str, Any]] = []
        self._flag = flag_rows
        self._upsert = upsert_rows

    def execute(self, query: str, params: Any = None) -> _Cursor:
        self.calls.append((query, params))
        if "ai_controls" in query:
            return _Cursor(self._flag)
        return _Cursor(self._upsert)


class FakePool:
    def __init__(self, conn: FakeConn) -> None:
        self.conn = conn

    @contextmanager
    def connection(self):
        yield self.conn


def _budget(flag_rows, upsert_rows=None) -> tuple[PgAiBudget, FakeConn]:
    conn = FakeConn(flag_rows, upsert_rows or [])
    return PgAiBudget(FakePool(conn)), conn


async def test_non_positive_limit_is_denied_without_touching_db() -> None:
    budget, conn = _budget([(True,)], [(1,)])
    assert await budget.allow_call(0) is False
    assert await budget.allow_call(-5) is False
    assert conn.calls == []


async def test_disabled_flag_denies_and_does_not_increment() -> None:
    budget, conn = _budget([(False,)], [(1,)])
    assert await budget.allow_call(200) is False
    assert len(conn.calls) == 1
    assert conn.calls[0][1] == (BEDROCK_FLAG_KEY,)


async def test_missing_flag_row_fails_closed() -> None:
    budget, conn = _budget([], [(1,)])
    assert await budget.allow_call(200) is False
    assert len(conn.calls) == 1


async def test_allowed_when_upsert_returns_row() -> None:
    budget, conn = _budget([(True,)], [(3,)])
    assert await budget.allow_call(200) is True
    upsert_query, params = conn.calls[1]
    assert "ON CONFLICT (day) DO UPDATE" in upsert_query
    assert "WHERE ai_usage_daily.calls < %(limit)s" in upsert_query
    assert params["limit"] == 200
    assert isinstance(params["day"], date)


async def test_denied_when_daily_limit_reached() -> None:
    # Upsert không trả dòng nào vì điều kiện calls < limit không còn đúng.
    budget, _ = _budget([(True,)], [])
    assert await budget.allow_call(200) is False


def test_day_boundary_uses_gmt7() -> None:
    # 18:30 UTC ngày 30/11 là 01:30 ngày 01/12 theo GMT+7.
    moment = datetime(2026, 11, 30, 18, 30, tzinfo=UTC)
    assert today_gmt7(moment) == date(2026, 12, 1)


def test_day_before_boundary_uses_gmt7() -> None:
    moment = datetime(2026, 11, 30, 16, 59, tzinfo=UTC)  # 23:59 GMT+7 ngày 30/11
    assert today_gmt7(moment) == date(2026, 11, 30)
