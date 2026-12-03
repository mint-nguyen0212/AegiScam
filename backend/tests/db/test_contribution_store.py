"""PgContributionStore với kết nối giả: ghi bản ghi received, trùng report_id, đếm theo khóa.

Không kết nối Postgres thật. Câu SQL được kiểm tra bằng chuỗi và tham số đã truyền. Hành vi
trên DB thật (ràng buộc unique, CHECK status) cần chạy tay ở mục integration.
"""

from __future__ import annotations

from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from typing import Any

import psycopg
import pytest

from app.ai.privacy.contribution import DuplicateContributionError, InvalidRegionCodeError
from app.core.config import Settings
from app.core.deps import get_contribution_store
from app.core.errors import AppError
from app.repositories.contributions import PgContributionStore
from app.schemas.ai_enums import AudienceGroup, ScenarioFamily
from app.schemas.contribution import AggregateKey, ContributionRecord

REPORT_ID = "5f0c8e2d-1b6a-4d97-8e34-9a2c7d6b0f15"
CREATED = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)
MASKED_SUMMARY = "Tin nhắn giả danh ngân hàng, yêu cầu chuyển tiền gấp. Số điện thoại đã che."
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
) -> tuple[PgContributionStore, FakeConn, FakePool]:
    conn = FakeConn(answers)
    pool = FakePool(conn)
    return PgContributionStore(pool), conn, pool


def _record(**overrides: Any) -> ContributionRecord:
    data: dict[str, Any] = {
        "report_id": REPORT_ID,
        "consent": True,
        "region_code": "HCM",
        "audience_group": AudienceGroup.ELDERLY,
        "masked_summary": MASKED_SUMMARY,
        "scenario_family": ScenarioFamily.BANK_OR_AUTHORITY_IMPERSONATION,
        "suspect_entities_normalized": ["chuyen-tien-gap.example", "0355550001"],
        "created_at": CREATED,
    }
    data.update(overrides)
    return ContributionRecord(**data)


async def test_save_contribution_writes_received_row_with_record_fields_only() -> None:
    store, conn, pool = _store()

    await store.save_contribution(_record())

    assert pool.opened == 1
    assert len(conn.calls) == 1
    query, params = conn.calls[0]
    assert "INSERT INTO contributions" in query
    # Giá trị đi qua tham số, không nối vào câu SQL (kể cả tóm tắt đã che).
    assert MASKED_SUMMARY not in query
    assert params[:6] == (
        REPORT_ID,
        "received",
        "HCM",
        "elderly",
        MASKED_SUMMARY,
        "bank_or_authority_impersonation",
    )
    assert params[6].obj == ["chuyen-tien-gap.example", "0355550001"]
    assert params[7] == CREATED
    assert params[8:] == (None, None, False, False)
    assert len(params) == 12


async def test_save_contribution_stores_null_audience_and_region_when_not_chosen() -> None:
    store, conn, _ = _store()

    await store.save_contribution(_record(region_code=None, audience_group=None))

    _, params = conn.calls[0]
    assert params[2] is None
    assert params[3] is None


async def test_save_contribution_rejects_declined_record_without_db_call() -> None:
    store, conn, _ = _store()

    with pytest.raises(ValueError, match="consent"):
        await store.save_contribution(_record(consent=False))

    assert conn.calls == []


async def test_save_contribution_rejects_invalid_report_id_without_db_call() -> None:
    store, conn, _ = _store()

    with pytest.raises(ValueError, match="UUID"):
        await store.save_contribution(_record(report_id="x'; DROP TABLE contributions; --"))

    assert conn.calls == []


async def test_save_contribution_rejects_invalid_region_code_without_db_call() -> None:
    store, conn, _ = _store()

    with pytest.raises(InvalidRegionCodeError):
        await store.save_contribution(_record(region_code="ho chi minh"))

    assert conn.calls == []


async def test_duplicate_report_id_maps_to_duplicate_error() -> None:
    unique_violation = psycopg.errors.UniqueViolation("duplicate key value")
    store, _, _ = _store({"INSERT INTO contributions": unique_violation})

    with pytest.raises(DuplicateContributionError) as info:
        await store.save_contribution(_record())

    assert info.value.report_id == REPORT_ID


async def test_other_database_errors_are_not_converted_to_duplicate() -> None:
    store, _, _ = _store({"INSERT INTO contributions": psycopg.OperationalError("mất kết nối")})

    with pytest.raises(psycopg.OperationalError):
        await store.save_contribution(_record())


async def test_count_distinct_reporters_filters_by_key_and_parameterizes() -> None:
    store, conn, _ = _store({"SELECT count(DISTINCT reporter_hash)": [(7,)]})
    key = AggregateKey(
        period="30d",
        scenario_family=ScenarioFamily.LOAN_SCAM,
        region_code="HCM",
        audience_group=AudienceGroup.STUDENT,
    )
    before = datetime.now(UTC)

    count = await store.count_distinct_reporters(key)

    assert count == 7
    query, params = conn.calls[0]
    assert "status = %s" in query
    assert "stats_consent" in query
    assert "reporter_hash IS NOT NULL" in query
    assert "created_at >= %s" in query
    assert "scenario_family = %s" in query
    assert "region_code = %s" in query
    assert "audience_group = %s" in query
    # Giá trị do người dùng chọn không được xuất hiện trong câu SQL.
    assert "loan_scam" not in query
    assert "HCM" not in query
    assert "student" not in query
    assert params[0] == "received"
    cutoff = params[1]
    assert before - timedelta(days=30) - timedelta(seconds=5) <= cutoff
    assert cutoff <= before - timedelta(days=30) + timedelta(seconds=5)
    assert params[2:] == ("loan_scam", "HCM", "student")


async def test_count_all_period_without_filters_has_no_time_cutoff() -> None:
    store, conn, _ = _store({"SELECT count(DISTINCT reporter_hash)": [(0,)]})

    count = await store.count_distinct_reporters(AggregateKey(period="all"))

    assert count == 0
    query, params = conn.calls[0]
    assert "created_at" not in query
    assert params == ("received",)
    assert "campaign_id" not in query


async def test_count_returns_zero_when_query_returns_no_row() -> None:
    store, _, _ = _store()

    assert await store.count_distinct_reporters(AggregateKey(period="7d")) == 0


def test_get_contribution_store_is_pg_store_when_database_url_is_set(monkeypatch) -> None:
    monkeypatch.setattr("app.core.db.get_sync_pool", lambda url: object())
    monkeypatch.setattr(
        "app.core.deps.get_settings",
        lambda: Settings(_env_file=None, DATABASE_URL=DATABASE_URL),
    )

    assert isinstance(get_contribution_store(), PgContributionStore)


def test_get_contribution_store_is_503_without_database_url(monkeypatch) -> None:
    monkeypatch.setattr(
        "app.core.deps.get_settings",
        lambda: Settings(_env_file=None, DATABASE_URL=None),
    )

    with pytest.raises(AppError) as info:
        get_contribution_store()

    assert info.value.status == 503
    assert info.value.code == "service_not_configured"


# --- Thống kê theo chiến dịch (D12) ---

REPORTER_HASH = "a" * 64


async def test_insert_resolves_campaign_by_approved_subselect_and_parameterizes() -> None:
    store, conn, _ = _store()

    await store.save_contribution(
        _record(
            campaign_id="cv-don-hang-nhanh",
            reporter_hash=REPORTER_HASH,
            stats_consent=True,
        )
    )

    query, params = conn.calls[0]
    # Campaign được kiểm tra ngay trong câu INSERT: không tồn tại hoặc chưa duyệt thì thành NULL.
    assert "(SELECT id FROM campaigns WHERE id = %s AND status = 'approved')" in query
    assert query.count("%s") == 12
    assert "campaign_id" in query
    assert "reporter_hash" in query
    assert "stats_consent" in query
    assert "is_sample" in query
    # Giá trị không được nội suy vào SQL.
    assert "cv-don-hang-nhanh" not in query
    assert REPORTER_HASH not in query
    assert params[8:] == ("cv-don-hang-nhanh", REPORTER_HASH, True, False)


async def test_insert_passes_none_campaign_through_the_same_subselect() -> None:
    store, conn, _ = _store()

    await store.save_contribution(_record())

    query, params = conn.calls[0]
    assert "status = 'approved'" in query
    assert params[8] is None
    assert params[9] is None
    assert params[10] is False


async def test_insert_never_writes_raw_reporter_token_column() -> None:
    store, conn, _ = _store()

    await store.save_contribution(_record(reporter_hash=REPORTER_HASH, stats_consent=True))

    query, _ = conn.calls[0]
    assert "reporter_token" not in query


async def test_count_filters_by_campaign_when_key_has_campaign() -> None:
    store, conn, _ = _store({"SELECT count(DISTINCT reporter_hash)": [(5,)]})
    key = AggregateKey(period="all", campaign_id="cv-don-hang-nhanh", region_code="29")

    count = await store.count_distinct_reporters(key)

    assert count == 5
    query, params = conn.calls[0]
    assert "campaign_id = %s" in query
    assert "cv-don-hang-nhanh" not in query
    assert params == ("received", "cv-don-hang-nhanh", "29")


async def test_count_only_counts_eligible_real_rows() -> None:
    store, conn, _ = _store({"SELECT count(DISTINCT reporter_hash)": [(0,)]})

    await store.count_distinct_reporters(AggregateKey(period="all"))

    query, _ = conn.calls[0]
    assert "count(DISTINCT reporter_hash)" in query
    assert "status = %s" in query
    assert "stats_consent" in query
    assert "reporter_hash IS NOT NULL" in query
    assert "NOT is_sample" in query
