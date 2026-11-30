"""Test integration cho DB và Storage thật. CHỈ chạy tay, không chạy trong CI.

Chạy khi đã có backend/.env và migration đã áp dụng:
    backend\\.venv\\Scripts\\python.exe -m pytest -q -m integration backend\\tests\\db

Test tự tạo và xóa dữ liệu của chính nó (report, file thử). Không đụng dữ liệu khác.
"""

from __future__ import annotations

import uuid

import httpx
import psycopg
import pytest
from psycopg_pool import ConnectionPool

from app.core.config import Settings
from app.repositories.ai_budget import PgAiBudget, today_gmt7
from app.repositories.reports import PgReportRepository
from app.schemas.ai_enums import EvidenceKind
from app.schemas.errors import ErrorBody
from app.services.storage import EvidenceStorage

pytestmark = pytest.mark.integration

_SETTINGS = Settings()
_DSN = _SETTINGS.DATABASE_URL.get_secret_value() if _SETTINGS.DATABASE_URL else None
_KEY = (
    _SETTINGS.SUPABASE_SERVICE_ROLE_KEY.get_secret_value()
    if _SETTINGS.SUPABASE_SERVICE_ROLE_KEY
    else None
)

needs_db = pytest.mark.skipif(not _DSN, reason="thiếu DATABASE_URL trong backend/.env")
needs_storage = pytest.mark.skipif(
    not (_SETTINGS.SUPABASE_URL and _KEY), reason="thiếu SUPABASE_URL hoặc khóa service"
)


@pytest.fixture
def pool():
    assert _DSN is not None
    with ConnectionPool(_DSN, min_size=1, max_size=2, kwargs={"connect_timeout": 15}) as p:
        yield p


@needs_db
def test_schema_migrations_recorded_and_tables_exist() -> None:
    with psycopg.connect(_DSN, connect_timeout=15) as conn:
        applied = {r[0] for r in conn.execute("SELECT filename FROM schema_migrations").fetchall()}
        assert "202611301200_init.sql" in applied
        tables = {
            r[0]
            for r in conn.execute(
                "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'"
            ).fetchall()
        }
    expected = {
        "reports",
        "evidences",
        "extracted_entities",
        "campaigns",
        "campaign_reports",
        "blocklist_entities",
        "alerts",
        "chat_sessions",
        "chat_messages",
        "contributions",
    }
    assert expected <= tables


@needs_db
async def test_report_roundtrip_and_cleanup(pool: ConnectionPool) -> None:
    repo = PgReportRepository(pool)
    report_id = await repo.create_report()
    try:
        await repo.add_evidence(
            report_id, kind=EvidenceKind.TEXT, position=0, text_content="văn bản đã che"
        )
        await repo.set_failed(
            report_id, ErrorBody(code="analysis_timeout", message="Quá thời gian.")
        )
        stored = await repo.get_report(report_id)
        assert stored is not None
        assert stored.status == "failed"
        evidences = await repo.list_evidences(report_id)
        assert [e.position for e in evidences] == [0]
    finally:
        await repo.delete_report(report_id)
    assert await repo.get_report(report_id) is None


@needs_db
def test_ai_controls_seeded_and_budget_tables_exist() -> None:
    with psycopg.connect(_DSN, connect_timeout=15) as conn:
        flag = conn.execute(
            "SELECT enabled FROM ai_controls WHERE key = 'bedrock_enabled'"
        ).fetchone()
        usage = conn.execute("SELECT to_regclass('public.ai_usage_daily') IS NOT NULL").fetchone()
    assert flag is not None
    assert usage[0] is True


@needs_db
async def test_allow_call_enforces_limit_on_today_counter(pool: ConnectionPool) -> None:
    # Test này tăng bộ đếm ngày thật thêm 1 lượt. Chỉ chạy tay.
    budget = PgAiBudget(pool)
    with psycopg.connect(_DSN, connect_timeout=15) as conn:
        flag = conn.execute(
            "SELECT enabled FROM ai_controls WHERE key = 'bedrock_enabled'"
        ).fetchone()
        if flag is None or not flag[0]:
            pytest.skip("bedrock_enabled đang tắt, không kiểm tra bộ đếm")
        row = conn.execute(
            "SELECT calls FROM ai_usage_daily WHERE day = %s", (today_gmt7(),)
        ).fetchone()
    current = row[0] if row else 0
    limit = current + 1
    assert await budget.allow_call(limit) is True
    assert await budget.allow_call(limit) is False


@needs_db
async def test_get_report_unknown_uuid_returns_none(pool: ConnectionPool) -> None:
    repo = PgReportRepository(pool)
    assert await repo.get_report(str(uuid.uuid4())) is None
    assert await repo.get_report("not-a-uuid") is None


@needs_storage
async def test_private_bucket_blocks_anonymous_access_and_signed_url_works() -> None:
    from supabase import create_client

    client = create_client(_SETTINGS.SUPABASE_URL, _KEY)
    storage = EvidenceStorage(client, _SETTINGS.SUPABASE_STORAGE_BUCKET, 300)
    report_id = str(uuid.uuid4())
    evidence_id = str(uuid.uuid4())
    payload = b"\x89PNG\r\n\x1a\n-integration-test"
    path = await storage.upload_evidence(report_id, evidence_id, payload, "image/png")
    try:
        public_url = (
            f"{_SETTINGS.SUPABASE_URL.rstrip('/')}/storage/v1/object/public/"
            f"{_SETTINGS.SUPABASE_STORAGE_BUCKET}/{path}"
        )
        anon = httpx.get(public_url, timeout=20)
        assert anon.status_code in (400, 401, 403, 404)
        assert payload not in anon.content

        signed = await storage.signed_url(path)
        fetched = httpx.get(signed, timeout=20)
        assert fetched.status_code == 200
        assert fetched.content == payload
    finally:
        await storage.delete_many([path])
