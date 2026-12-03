"""Thống kê bản đồ Ổ dịch theo chiến dịch x tỉnh/thành, đọc từ `contributions` (T-13, D12).

Chỉ đọc. Một hàng được đếm khi đủ MỌI điều kiện: `status = 'received'`, `stats_consent`, đúng
`campaign_id`, có `region_code`, có `reporter_hash`, và `is_sample` đúng nguồn. Nguồn sample và
live không bao giờ trộn: `is_sample` luôn là tham số bắt buộc. Truy vấn tham số hóa hoàn toàn;
chỉ các mẩu SQL cố định được ghép, mọi giá trị đi qua `%s`.

Repository trả số THẬT. Ngưỡng k ≥ 5 do tầng service áp dụng (services/outbreak_stats.py).
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Final, Protocol, TypeVar

from app.repositories.campaigns import PERIOD_DAYS, ConnectionPool

T = TypeVar("T")

_BASE_SQL: Final = """
    SELECT region_code,
           COUNT(DISTINCT reporter_hash) AS reporter_count,
           COUNT(*) AS report_total,
           MAX(created_at) AS last_reported_at
    FROM contributions
    WHERE status = 'received'
      AND stats_consent
      AND campaign_id = %s
      AND region_code IS NOT NULL
      AND reporter_hash IS NOT NULL
      AND is_sample = %s
"""
_PERIOD_CLAUSE: Final = "      AND created_at >= now() - make_interval(days => %s)\n"
_REGION_CLAUSE: Final = "      AND region_code = %s\n"
_GROUP_CLAUSE: Final = "    GROUP BY region_code\n"


@dataclass(frozen=True)
class RegionAggregate:
    """Số liệu thật của một tỉnh/thành. Chưa qua ngưỡng k ≥ 5."""

    region_code: str
    reporter_count: int
    report_total: int
    last_reported_at: datetime | None


class OutbreakStatsReader(Protocol):
    async def region_aggregates(
        self,
        *,
        campaign_id: str,
        period: str,
        is_sample: bool,
        region_code: str | None = None,
    ) -> list[RegionAggregate]: ...


def build_aggregate_query(
    *, campaign_id: str, period: str, is_sample: bool, region_code: str | None
) -> tuple[str, list[Any]]:
    """Dựng câu SQL và danh sách tham số. `period` sai thì ValueError."""
    if period not in PERIOD_DAYS:
        raise ValueError(f"period không hợp lệ: {period}")
    sql = _BASE_SQL
    params: list[Any] = [campaign_id, is_sample]
    days = PERIOD_DAYS[period]
    if days is not None:
        sql += _PERIOD_CLAUSE
        params.append(days)
    if region_code is not None:
        sql += _REGION_CLAUSE
        params.append(region_code)
    return sql + _GROUP_CLAUSE, params


class PgOutbreakStatsRepository:
    """Cài `OutbreakStatsReader` trên pool psycopg đồng bộ, chạy trong thread."""

    def __init__(self, pool: ConnectionPool) -> None:
        self._pool = pool

    async def _run(self, job: Callable[[Any], T]) -> T:
        def _in_thread() -> T:
            with self._pool.connection() as conn:
                return job(conn)

        return await asyncio.to_thread(_in_thread)

    async def region_aggregates(
        self,
        *,
        campaign_id: str,
        period: str,
        is_sample: bool,
        region_code: str | None = None,
    ) -> list[RegionAggregate]:
        sql, params = build_aggregate_query(
            campaign_id=campaign_id,
            period=period,
            is_sample=is_sample,
            region_code=region_code,
        )

        def job(conn: Any) -> list[tuple[Any, ...]]:
            return conn.execute(sql, params).fetchall()

        rows = await self._run(job)
        return [
            RegionAggregate(
                region_code=str(code),
                reporter_count=int(reporters),
                report_total=int(total),
                last_reported_at=last,
            )
            for code, reporters, total, last in rows
        ]
