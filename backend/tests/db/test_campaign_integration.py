"""Kiểm tra campaign trên Postgres thật. CHỈ đọc, không ghi. CHỈ chạy tay, không chạy trong CI.

Chạy khi backend/.env có DATABASE_URL và migration cùng seed campaign đã áp dụng:
    python -m pytest -q -m integration tests\\db\\test_campaign_integration.py
Không ghi dữ liệu. Test tự bỏ qua khi thiếu DATABASE_URL.
"""

from __future__ import annotations

import pytest
from psycopg_pool import ConnectionPool

from app.core.config import Settings
from app.repositories.campaigns import PgCampaignRepository, read_stored_embedding_spec

pytestmark = pytest.mark.integration

_SETTINGS = Settings()
_DSN = _SETTINGS.DATABASE_URL.get_secret_value() if _SETTINGS.DATABASE_URL else None
needs_db = pytest.mark.skipif(not _DSN, reason="thiếu DATABASE_URL trong backend/.env")


@pytest.fixture
def pool():
    assert _DSN is not None
    with ConnectionPool(_DSN, min_size=1, max_size=2, kwargs={"connect_timeout": 15}) as p:
        yield p


@needs_db
async def test_seeded_embedding_spec_is_single_model(pool: ConnectionPool) -> None:
    model, dim = read_stored_embedding_spec(pool)
    assert (model, dim) == ("voyage-4-lite", 1024)


@needs_db
async def test_search_similar_returns_only_approved_and_ranks_self_first(
    pool: ConnectionPool,
) -> None:
    model, dim = read_stored_embedding_spec(pool)
    repo = PgCampaignRepository(pool, embedding_model=model, embedding_dim=dim)
    with pool.connection() as conn:
        campaign_id, text = conn.execute(
            "SELECT campaign_id, embedding::text FROM campaign_embeddings "
            "ORDER BY campaign_id LIMIT 1"
        ).fetchone()
        statuses = {
            row[0]: row[1] for row in conn.execute("SELECT id, status FROM campaigns").fetchall()
        }
    vector = [float(value) for value in text.strip("[]").split(",")]

    results = await repo.search_similar(vector, None, 3)

    assert results, "seed đã nạp nhưng search không trả kết quả"
    assert results[0].campaign_id == campaign_id
    assert results[0].similarity is not None and results[0].similarity > 0.99
    assert all(statuses[candidate.campaign_id] == "approved" for candidate in results)


@needs_db
async def test_public_list_covers_all_seeded_sample_campaigns(pool: ConnectionPool) -> None:
    model, dim = read_stored_embedding_spec(pool)
    repo = PgCampaignRepository(pool, embedding_model=model, embedding_dim=dim)
    page = await repo.list_public(period="all", scenario=None, group=None, page=1, page_size=100)
    assert page.total >= 8
    assert all(item.is_sample for item in page.items)
