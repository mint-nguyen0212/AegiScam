"""PgCampaignRepository với kết nối giả: SQL tham số hóa, chỉ campaign approved, đúng Protocol.

Không kết nối Postgres thật. Kiểm tra thật trên DB nằm ở test_campaign_integration.py (chạy tay).
"""

from __future__ import annotations

import math
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, date, datetime
from typing import Any

import pytest

from app.ai.interfaces import CampaignCandidate, CampaignRepository
from app.repositories.campaigns import PgCampaignRepository, read_stored_embedding_spec
from app.schemas.ai_enums import AudienceGroup, CampaignStatus, EntityType, ScenarioFamily
from app.schemas.outbreaks import RelatedEntity, TimelineEvent

MODEL = "voyage-4-lite"
DIM = 1024
FIRST = datetime(2026, 9, 3, tzinfo=UTC)
LAST = datetime(2026, 10, 15, tzinfo=UTC)


class _Cursor:
    def __init__(self, rows: list[tuple[Any, ...]]) -> None:
        self._rows = rows

    def fetchone(self) -> tuple[Any, ...] | None:
        return self._rows[0] if self._rows else None

    def fetchall(self) -> list[tuple[Any, ...]]:
        return list(self._rows)


class FakeConn:
    """Ghi lại mọi câu SQL và tham số. Trả các dòng đã cài sẵn theo thứ tự gọi."""

    def __init__(self, responses: list[list[tuple[Any, ...]]] | None = None) -> None:
        self.calls: list[tuple[str, Any]] = []
        self._responses = list(responses or [])

    def execute(self, query: str, params: Any = None) -> _Cursor:
        self.calls.append((query, params))
        rows = self._responses.pop(0) if self._responses else []
        return _Cursor(rows)


class FakePool:
    def __init__(self, conn: FakeConn) -> None:
        self.conn = conn
        self.opened = 0

    @contextmanager
    def connection(self) -> Iterator[FakeConn]:
        self.opened += 1
        yield self.conn


def _repo(
    responses: list[list[tuple[Any, ...]]] | None = None,
    *,
    model: str = MODEL,
    dim: int = DIM,
) -> tuple[PgCampaignRepository, FakeConn, FakePool]:
    conn = FakeConn(responses)
    pool = FakePool(conn)
    return PgCampaignRepository(pool, embedding_model=model, embedding_dim=dim), conn, pool


# Thứ tự cột phải khớp với SELECT của repository (không có cột similarity).
CANDIDATE_ROW = (
    "cv-don-hang-nhanh",
    "Lừa cộng tác viên đẩy đơn hàng (dữ liệu mẫu)",
    "fake_recruitment",
    "Giả mạo tuyển cộng tác viên đẩy đơn.",
    ["Hứa thu nhập cao trong thời gian ngắn"],
    ["Nạp tiền đặt cọc để kích hoạt tài khoản"],
    "approved",
)

# Thứ tự cột phải khớp với SELECT của danh sách và chi tiết công khai.
PUBLIC_ROW = (
    "cv-don-hang-nhanh",
    "Lừa cộng tác viên đẩy đơn hàng (dữ liệu mẫu)",
    "fake_recruitment",
    "Giả mạo tuyển cộng tác viên đẩy đơn.",
    FIRST,
    LAST,
    18,
    11,
    ["jobseeker", "student"],
    ["Hứa thu nhập cao trong thời gian ngắn"],
    ["Yêu cầu nạp tiền trước khi nhận việc"],
    [{"date": "2026-09-03", "event": "Bắt đầu xuất hiện tin nhắn tuyển"}],
    ["Nạp tiền đặt cọc để kích hoạt tài khoản"],
    True,
)


def _vector(value: float = 0.1) -> list[float]:
    return [value] * DIM


# --- Protocol và thuộc tính embedding ---


def test_repository_satisfies_campaign_repository_protocol() -> None:
    repo, _, _ = _repo()
    typed: CampaignRepository = repo  # kiểm tra kiểu tĩnh với mypy/pyright
    assert typed is repo


def test_repository_declares_stored_embedding_model_and_dim() -> None:
    repo, _, _ = _repo(model=MODEL, dim=DIM)
    assert repo.embedding_model == "voyage-4-lite"
    assert repo.embedding_dim == 1024


# --- search_similar ---


async def test_search_similar_queries_only_approved_campaigns() -> None:
    repo, conn, _ = _repo([[]])
    await repo.search_similar(_vector(), None, 3)
    query, _ = conn.calls[0]
    assert "c.status = 'approved'" in query
    assert "campaign_embeddings" in query


async def test_search_similar_filters_stored_model_and_dim_as_parameters() -> None:
    repo, conn, _ = _repo([[]])
    await repo.search_similar(_vector(), None, 3)
    query, params = conn.calls[0]
    assert "e.model = %s" in query
    assert "e.dim = %s" in query
    assert MODEL in params
    assert DIM in params


async def test_search_similar_sends_vector_as_bound_parameter() -> None:
    repo, conn, _ = _repo([[]])
    await repo.search_similar([0.25] * DIM, None, 3)
    query, params = conn.calls[0]
    literal = next(p for p in params if isinstance(p, str) and p.startswith("["))
    assert literal.startswith("[0.25,0.25")
    assert literal.endswith("0.25]")
    assert "0.25" not in query
    assert "::vector" in query


async def test_search_similar_ranks_same_scenario_family_first() -> None:
    repo, conn, _ = _repo([[]])
    await repo.search_similar(_vector(), ScenarioFamily.INVESTMENT_SCAM.value, 3)
    query, _ = conn.calls[0]
    assert "CASE WHEN c.scenario_family = %s THEN 0 ELSE 1 END" in query


async def test_search_similar_maps_rows_to_approved_candidates() -> None:
    # Hàng tìm kiếm có thêm cột similarity ở cuối.
    repo, _, _ = _repo([[(*CANDIDATE_ROW, 0.83)]])
    results = await repo.search_similar(_vector(), None, 3)
    assert len(results) == 1
    candidate = results[0]
    assert isinstance(candidate, CampaignCandidate)
    assert candidate.similarity == pytest.approx(0.83)
    assert candidate.campaign_id == "cv-don-hang-nhanh"
    assert candidate.scenario_family is ScenarioFamily.FAKE_RECRUITMENT
    assert candidate.status is CampaignStatus.APPROVED
    assert candidate.psychological_tactics == ["Hứa thu nhập cao trong thời gian ngắn"]
    assert candidate.requested_actions == ["Nạp tiền đặt cọc để kích hoạt tài khoản"]


async def test_search_similar_passes_limit_as_parameter() -> None:
    repo, conn, _ = _repo([[]])
    await repo.search_similar(_vector(), None, 7)
    query, params = conn.calls[0]
    assert "LIMIT %s" in query
    assert params[-1] == 7


async def test_search_similar_rejects_wrong_dimension_without_database() -> None:
    repo, conn, pool = _repo()
    with pytest.raises(ValueError, match="sai số chiều"):
        await repo.search_similar([0.1] * 768, None, 3)
    assert conn.calls == []
    assert pool.opened == 0


async def test_search_similar_rejects_non_finite_vector() -> None:
    repo, conn, _ = _repo()
    bad = _vector()
    bad[5] = math.nan
    with pytest.raises(ValueError, match="không hữu hạn"):
        await repo.search_similar(bad, None, 3)
    assert conn.calls == []


async def test_search_similar_zero_limit_skips_database() -> None:
    repo, conn, _ = _repo()
    assert await repo.search_similar(_vector(), None, 0) == []
    assert conn.calls == []


async def test_search_similar_zero_vector_returns_empty_without_database() -> None:
    repo, conn, _ = _repo()
    assert await repo.search_similar([0.0] * DIM, None, 3) == []
    assert conn.calls == []


async def test_search_similar_keeps_scenario_family_out_of_sql_text() -> None:
    malicious = "x'; DROP TABLE campaigns; --"
    repo, conn, _ = _repo([[]])
    await repo.search_similar(_vector(), malicious, 3)
    query, params = conn.calls[0]
    assert malicious not in query
    assert malicious in params


# --- get_campaigns ---


async def test_get_campaigns_returns_requested_order_without_duplicates() -> None:
    other = (
        "bank-xac-minh-tai-khoan",
        "Mạo danh ngân hàng (dữ liệu mẫu)",
        "bank_or_authority_impersonation",
        "Giả mạo ngân hàng.",
        [],
        [],
        "approved",
    )
    repo, _, _ = _repo([[other, CANDIDATE_ROW]])
    results = await repo.get_campaigns(
        ["bank-xac-minh-tai-khoan", "cv-don-hang-nhanh", "bank-xac-minh-tai-khoan", "khong-co"]
    )
    assert [c.campaign_id for c in results] == [
        "bank-xac-minh-tai-khoan",
        "cv-don-hang-nhanh",
    ]
    assert all(c.similarity is None for c in results)
    assert all(c.status is CampaignStatus.APPROVED for c in results)


async def test_get_campaigns_queries_approved_with_array_parameter() -> None:
    repo, conn, _ = _repo([[]])
    await repo.get_campaigns(["a", "b"])
    query, params = conn.calls[0]
    assert "c.status = 'approved'" in query
    assert "c.id = ANY(%s)" in query
    assert params == (["a", "b"],)


async def test_get_campaigns_with_no_ids_skips_database() -> None:
    repo, conn, _ = _repo()
    assert await repo.get_campaigns([]) == []
    assert conn.calls == []


# --- Danh sách công khai ---


async def test_list_public_binds_filters_and_pagination_as_parameters() -> None:
    repo, conn, _ = _repo([[(1,)], [PUBLIC_ROW]])
    page = await repo.list_public(
        period="30d",
        scenario=ScenarioFamily.FAKE_RECRUITMENT,
        group=AudienceGroup.JOBSEEKER,
        page=2,
        page_size=10,
    )
    assert page.total == 1
    count_query, count_params = conn.calls[0]
    rows_query, rows_params = conn.calls[1]
    assert "c.status = 'approved'" in count_query
    assert "c.status = 'approved'" in rows_query
    assert any(isinstance(p, datetime) for p in count_params)
    assert "fake_recruitment" in count_params
    assert '["jobseeker"]' in count_params
    assert list(rows_params[-2:]) == [10, 10]  # LIMIT 10, OFFSET (2 - 1) * 10


async def test_list_public_period_all_adds_no_time_clause() -> None:
    repo, conn, _ = _repo([[(0,)], []])
    await repo.list_public(period="all", scenario=None, group=None, page=1, page_size=20)
    count_query, _ = conn.calls[0]
    assert "now()" not in count_query


async def test_list_public_period_filters_on_last_seen_with_cutoff_parameter() -> None:
    repo, conn, _ = _repo([[(0,)], []])
    before = datetime.now(UTC)
    await repo.list_public(period="7d", scenario=None, group=None, page=1, page_size=20)
    count_query, count_params = conn.calls[0]
    assert "c.last_seen >= %s" in count_query
    cutoffs = [p for p in count_params if isinstance(p, datetime)]
    assert len(cutoffs) == 1
    # Mốc cắt cách thời điểm gọi đúng 7 ngày (sai số vài giây).
    gap = before - cutoffs[0]
    assert abs(gap.total_seconds() - 7 * 86400) < 60


async def test_list_public_rejects_unknown_period() -> None:
    repo, conn, _ = _repo()
    with pytest.raises(ValueError, match="period"):
        await repo.list_public(period="1y", scenario=None, group=None, page=1, page_size=20)
    assert conn.calls == []


async def test_list_public_orders_newest_first() -> None:
    repo, conn, _ = _repo([[(0,)], []])
    await repo.list_public(period="all", scenario=None, group=None, page=1, page_size=20)
    rows_query, _ = conn.calls[1]
    assert "ORDER BY c.last_seen DESC NULLS LAST, c.id" in rows_query


async def test_list_public_maps_rows_to_records() -> None:
    repo, _, _ = _repo([[(1,)], [PUBLIC_ROW]])
    page = await repo.list_public(period="all", scenario=None, group=None, page=1, page_size=20)
    assert page.total == 1
    record = page.items[0]
    assert record.id == "cv-don-hang-nhanh"
    assert record.report_count == 18
    assert record.distinct_reporters == 11
    assert record.audience_groups == [AudienceGroup.JOBSEEKER, AudienceGroup.STUDENT]
    assert record.timeline == [
        TimelineEvent(
            date=date(2026, 9, 3),
            event="Bắt đầu xuất hiện tin nhắn tuyển",
        )
    ]
    assert record.is_sample is True


async def test_list_public_empty_result_returns_no_items() -> None:
    repo, _, _ = _repo([[(0,)], []])
    page = await repo.list_public(period="all", scenario=None, group=None, page=1, page_size=20)
    assert page.total == 0
    assert page.items == []


# --- Chi tiết công khai ---


async def test_get_public_detail_queries_only_approved() -> None:
    repo, conn, _ = _repo([[]])
    assert await repo.get_public_detail("cv-ban-nhap") is None
    query, params = conn.calls[0]
    assert "c.status = 'approved'" in query
    assert params == ("cv-ban-nhap",)


async def test_get_public_detail_returns_related_entities_capped_at_limit() -> None:
    entity_rows = [
        ("bank_account", "9999123456780"),
        ("domain", "congtac-nhanh.example"),
    ]
    repo, conn, _ = _repo([[PUBLIC_ROW], entity_rows])
    detail = await repo.get_public_detail("cv-don-hang-nhanh", entity_limit=10)
    assert detail is not None
    assert detail.campaign.id == "cv-don-hang-nhanh"
    assert detail.related_entities == [
        RelatedEntity(type=EntityType.BANK_ACCOUNT, normalized_value="9999123456780"),
        RelatedEntity(type=EntityType.DOMAIN, normalized_value="congtac-nhanh.example"),
    ]
    entity_query, entity_params = conn.calls[1]
    assert "FROM blocklist_entities" in entity_query
    assert "LIMIT %s" in entity_query
    assert entity_params == ("cv-don-hang-nhanh", 10)


# --- Đọc model embedding đã lưu ---


def test_read_stored_spec_returns_single_model() -> None:
    conn = FakeConn([[(MODEL, DIM)]])
    assert read_stored_embedding_spec(FakePool(conn)) == (MODEL, DIM)


def test_read_stored_spec_fails_closed_when_no_vectors() -> None:
    conn = FakeConn([[]])
    assert read_stored_embedding_spec(FakePool(conn)) == ("", 0)


def test_read_stored_spec_fails_closed_when_models_differ() -> None:
    conn = FakeConn([[(MODEL, DIM), ("voyage-4", DIM)]])
    assert read_stored_embedding_spec(FakePool(conn)) == ("", 0)
