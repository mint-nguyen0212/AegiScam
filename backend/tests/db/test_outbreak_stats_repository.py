"""PgOutbreakStatsRepository với kết nối giả: điều kiện đếm D12, tham số hóa hoàn toàn.

Không kết nối Postgres thật. Migration thống kê chưa được áp lên DB thật khi viết test này.
"""

from __future__ import annotations

import asyncio
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from typing import Any

import pytest

from app.repositories.outbreak_stats import (
    OutbreakStatsReader,
    PgOutbreakStatsRepository,
    RegionAggregate,
    build_aggregate_query,
)

LAST = datetime(2026, 11, 30, 18, 30, tzinfo=UTC)


class _Cursor:
    def __init__(self, rows: list[tuple[Any, ...]]) -> None:
        self._rows = rows

    def fetchall(self) -> list[tuple[Any, ...]]:
        return list(self._rows)


class FakeConn:
    def __init__(self, rows: list[tuple[Any, ...]]) -> None:
        self.calls: list[tuple[str, Any]] = []
        self._rows = rows

    def execute(self, query: str, params: Any = None) -> _Cursor:
        self.calls.append((query, params))
        return _Cursor(self._rows)


class FakePool:
    def __init__(self, conn: FakeConn) -> None:
        self.conn = conn

    @contextmanager
    def connection(self) -> Iterator[FakeConn]:
        yield self.conn


def _normalized(sql: str) -> str:
    return " ".join(sql.split())


def test_query_has_every_mandatory_counting_condition() -> None:
    sql, _ = build_aggregate_query(campaign_id="c1", period="all", is_sample=True, region_code=None)
    text = _normalized(sql)
    assert "FROM contributions" in text
    assert "status = 'received'" in text
    assert "AND stats_consent" in text
    assert "AND campaign_id = %s" in text
    assert "AND region_code IS NOT NULL" in text
    assert "AND reporter_hash IS NOT NULL" in text
    assert "AND is_sample = %s" in text
    assert "COUNT(DISTINCT reporter_hash)" in text
    assert "COUNT(*)" in text
    assert "MAX(created_at)" in text
    assert "GROUP BY region_code" in text


def test_query_for_all_period_has_no_time_filter() -> None:
    sql, params = build_aggregate_query(
        campaign_id="c1", period="all", is_sample=True, region_code=None
    )
    assert "created_at >=" not in sql
    assert params == ["c1", True]


@pytest.mark.parametrize(("period", "days"), [("7d", 7), ("30d", 30), ("90d", 90)])
def test_query_for_period_uses_parameterized_interval(period: str, days: int) -> None:
    sql, params = build_aggregate_query(
        campaign_id="c1", period=period, is_sample=False, region_code=None
    )
    assert "created_at >= now() - make_interval(days => %s)" in _normalized(sql)
    assert params == ["c1", False, days]
    assert str(days) not in sql


def test_query_filters_one_region_when_requested() -> None:
    sql, params = build_aggregate_query(
        campaign_id="c1", period="7d", is_sample=True, region_code="29"
    )
    assert "AND region_code = %s" in sql
    assert params == ["c1", True, 7, "29"]


def test_query_uses_only_placeholders_never_interpolated_values() -> None:
    hostile = "x'; DROP TABLE contributions; --"
    sql, params = build_aggregate_query(
        campaign_id=hostile, period="30d", is_sample=True, region_code="29' OR '1'='1"
    )
    assert hostile not in sql
    assert "OR '1'='1" not in sql
    assert sql.count("%s") == len(params) == 4
    assert hostile in params


def test_query_rejects_unknown_period() -> None:
    with pytest.raises(ValueError, match="period"):
        build_aggregate_query(campaign_id="c1", period="1y", is_sample=True, region_code=None)


def test_repository_executes_query_and_maps_rows() -> None:
    conn = FakeConn([("29", 12, 31, LAST), ("02", 3, 17, LAST)])
    repo = PgOutbreakStatsRepository(FakePool(conn))
    result = asyncio.run(
        repo.region_aggregates(campaign_id="c1", period="30d", is_sample=True, region_code=None)
    )
    assert result == [
        RegionAggregate("29", 12, 31, LAST),
        RegionAggregate("02", 3, 17, LAST),
    ]
    ((sql, params),) = conn.calls
    assert params == ["c1", True, 30]
    assert "is_sample = %s" in sql


def test_repository_passes_is_sample_flag_through_unchanged() -> None:
    for flag in (True, False):
        conn = FakeConn([])
        repo = PgOutbreakStatsRepository(FakePool(conn))
        asyncio.run(repo.region_aggregates(campaign_id="c1", period="all", is_sample=flag))
        assert conn.calls[0][1] == ["c1", flag]


def test_repository_satisfies_reader_protocol() -> None:
    repo: OutbreakStatsReader = PgOutbreakStatsRepository(FakePool(FakeConn([])))
    assert repo is not None
