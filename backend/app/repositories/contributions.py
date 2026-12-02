"""Repository đóng góp trên Postgres (T-12). Cài Protocol `ContributionStore` của interfaces.py.

Chỉ ghi bản ghi `received`. Hàm ghi không đụng campaign, Blocklist hay thống kê (kiro.md §4 mục 14).
Mỗi báo cáo có tối đa một bản ghi (ràng buộc unique trên `report_id`). Vi phạm được đổi thành
`DuplicateContributionError`. Mọi giá trị đi vào SQL qua tham số. Kết nối đồng bộ chạy trong
thread, cùng lý do với reports.py.
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any, Protocol, TypeVar

import psycopg
from psycopg.types.json import Jsonb

from app.ai.privacy.contribution import DuplicateContributionError, validate_region_code
from app.schemas.ai_enums import ContributionStatus
from app.schemas.contribution import AggregateKey, ContributionRecord

T = TypeVar("T")

_INSERT_SQL = """
INSERT INTO contributions
    (report_id, status, region_code, audience_group, masked_summary,
     scenario_family, suspect_entities, created_at)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
"""

# Số ngày của từng kỳ. "all" không có điều kiện thời gian.
_PERIOD_DAYS: dict[str, int] = {"7d": 7, "30d": 30, "90d": 90}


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


def _count_query(key: AggregateKey, now: datetime) -> tuple[str, tuple[Any, ...]]:
    """Dựng câu đếm. Các mảnh SQL là hằng số; giá trị người dùng chọn đi vào tham số."""
    clauses = ["status = %s"]
    params: list[Any] = [ContributionStatus.RECEIVED.value]

    days = _PERIOD_DAYS.get(key.period)
    if days is not None:
        clauses.append("created_at >= %s")
        params.append(now - timedelta(days=days))
    if key.scenario_family is not None:
        clauses.append("scenario_family = %s")
        params.append(key.scenario_family.value)
    if key.region_code is not None:
        clauses.append("region_code = %s")
        params.append(key.region_code)
    if key.audience_group is not None:
        clauses.append("audience_group = %s")
        params.append(key.audience_group.value)

    query = "SELECT count(*) FROM contributions WHERE " + " AND ".join(clauses)
    return query, tuple(params)


class PgContributionStore:
    """Cài `ContributionStore` trên pool psycopg đồng bộ, chạy trong thread."""

    def __init__(self, pool: ConnectionPool) -> None:
        self._pool = pool

    async def _run(self, job: Callable[[_Connection], T]) -> T:
        def _in_thread() -> T:
            with self._pool.connection() as conn:
                return job(conn)

        return await asyncio.to_thread(_in_thread)

    async def save_contribution(self, contribution: ContributionRecord) -> None:
        """Ghi bản ghi `received`. Ném `DuplicateContributionError` nếu báo cáo đã có đóng góp."""
        if not contribution.consent:
            raise ValueError("không lưu đóng góp khi chưa đồng ý (consent=false)")
        rid = _parse_uuid(contribution.report_id)
        if rid is None:
            raise ValueError("report_id không phải UUID")
        region_code = validate_region_code(contribution.region_code)

        params = (
            rid,
            ContributionStatus.RECEIVED.value,
            region_code,
            contribution.audience_group.value if contribution.audience_group else None,
            contribution.masked_summary,
            contribution.scenario_family.value,
            Jsonb(list(contribution.suspect_entities_normalized)),
            contribution.created_at,
        )

        def job(conn: _Connection) -> None:
            conn.execute(_INSERT_SQL, params)

        try:
            await self._run(job)
        except psycopg.errors.UniqueViolation as exc:
            # Ràng buộc unique duy nhất có thể vi phạm trên bảng này là report_id.
            # Khóa chính là UUID sinh ngẫu nhiên nên không trùng.
            raise DuplicateContributionError(contribution.report_id) from exc

    async def count_distinct_reporters(self, key: AggregateKey) -> int:
        """Đếm bản ghi `received` khớp khóa. Mỗi báo cáo chỉ có một bản ghi, nên đếm dòng
        tương đương đếm người báo cáo khác nhau. Ngưỡng k ≥ 5 do người gọi áp dụng.
        Chưa được gọi trong MVP (kiro.md D8)."""
        query, params = _count_query(key, datetime.now(UTC))

        def job(conn: _Connection) -> int:
            row = conn.execute(query, params).fetchone()
            return int(row[0]) if row is not None else 0

        return await self._run(job)
