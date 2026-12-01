"""PgBlocklistRepository với kết nối giả: SQL tham số hóa, chỉ nối campaign approved, upsert."""

from __future__ import annotations

from contextlib import contextmanager
from datetime import UTC, datetime
from typing import Any

import pytest
from pydantic import ValidationError

from app.repositories.blocklist import PgBlocklistRepository, SeedBlocklistRow
from app.schemas.ai_enums import BlocklistStatus, EntityType

FIRST = datetime(2026, 9, 3, 8, 0, tzinfo=UTC)
LAST = datetime(2026, 10, 15, 14, 30, tzinfo=UTC)


class _Cursor:
    def __init__(self, rows: list[tuple[Any, ...]]) -> None:
        self._rows = rows

    def fetchone(self) -> tuple[Any, ...] | None:
        return self._rows[0] if self._rows else None

    def fetchall(self) -> list[tuple[Any, ...]]:
        return list(self._rows)


class FakeConn:
    """Ghi lại mọi câu SQL và tham số. Trả về các dòng đã cài sẵn theo thứ tự gọi."""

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
    def connection(self):  # type: ignore[no-untyped-def]
        self.opened += 1
        yield self.conn


def _repo(
    responses: list[list[tuple[Any, ...]]] | None = None,
) -> tuple[PgBlocklistRepository, FakeConn, FakePool]:
    conn = FakeConn(responses)
    pool = FakePool(conn)
    return PgBlocklistRepository(pool), conn, pool


DOMAIN_ROW = (
    "domain",
    "congtac-nhanh.example",
    "congtac-nhanh.example",
    "reported",
    7,
    FIRST,
    LAST,
    True,
    "cv-don-hang-nhanh",
)


async def test_find_many_with_no_keys_never_touches_database() -> None:
    repo, conn, pool = _repo()
    assert await repo.find_many([]) == {}
    assert conn.calls == []
    assert pool.opened == 0


async def test_find_many_maps_row_to_record() -> None:
    repo, _, _ = _repo([[DOMAIN_ROW]])
    found = await repo.find_many([(EntityType.DOMAIN, "congtac-nhanh.example")])
    record = found[(EntityType.DOMAIN, "congtac-nhanh.example")]
    assert record.entity_type is EntityType.DOMAIN
    assert record.status is BlocklistStatus.REPORTED
    assert record.report_count == 7
    assert record.first_reported_at == FIRST
    assert record.last_reported_at == LAST
    assert record.campaign_id == "cv-don-hang-nhanh"
    assert record.is_sample is True


async def test_find_many_sends_values_only_as_parameters() -> None:
    malicious = "x'; DROP TABLE blocklist_entities; --"
    repo, conn, _ = _repo([[]])
    await repo.find_many([(EntityType.DOMAIN, malicious)])
    query, params = conn.calls[0]
    assert malicious not in query
    assert params == (["domain"], [malicious])


async def test_find_many_deduplicates_keys_and_sorts_them() -> None:
    repo, conn, _ = _repo([[]])
    await repo.find_many(
        [
            (EntityType.PHONE, "0900000123"),
            (EntityType.DOMAIN, "a.example"),
            (EntityType.PHONE, "0900000123"),
        ]
    )
    _, params = conn.calls[0]
    assert params == (["domain", "phone"], ["a.example", "0900000123"])


async def test_lookup_query_joins_only_approved_campaigns() -> None:
    repo, conn, _ = _repo([[]])
    await repo.find_many([(EntityType.PHONE, "0900000123")])
    query, _ = conn.calls[0]
    assert "c.status = 'approved'" in query
    assert "LEFT JOIN campaigns" in query


async def test_record_without_approved_campaign_has_no_campaign_id() -> None:
    row = (
        "phone",
        "0900000123",
        "0900000123",
        "pending_verification",
        2,
        FIRST,
        LAST,
        True,
        None,
    )
    repo, _, _ = _repo([[row]])
    record = await repo.get(EntityType.PHONE, "0900000123")
    assert record is not None
    assert record.status is BlocklistStatus.PENDING_VERIFICATION
    assert record.campaign_id is None


async def test_get_returns_none_when_no_row() -> None:
    repo, _, _ = _repo([[]])
    assert await repo.get(EntityType.DOMAIN, "khong-co.example") is None


async def test_existing_campaign_ids_passes_list_parameter() -> None:
    repo, conn, _ = _repo([[("a",), ("b",)]])
    assert await repo.existing_campaign_ids(["b", "a", "c"]) == {"a", "b"}
    query, params = conn.calls[0]
    assert "FROM campaigns" in query
    assert params == (["a", "b", "c"],)


async def test_existing_campaign_ids_with_no_input_skips_database() -> None:
    repo, conn, _ = _repo()
    assert await repo.existing_campaign_ids([]) == set()
    assert conn.calls == []


def _seed_row(**overrides: Any) -> SeedBlocklistRow:
    data: dict[str, Any] = {
        "entity_type": EntityType.PHONE,
        "normalized_value": "0900000301",
        "display_value": "0900000301",
        "status": BlocklistStatus.PENDING_VERIFICATION,
        "report_count": 2,
        "first_reported_at": FIRST,
        "last_reported_at": LAST,
        "campaign_id": None,
        "is_sample": True,
    }
    data.update(overrides)
    return SeedBlocklistRow.model_validate(data)


async def test_upsert_uses_on_conflict_and_keeps_sample_flag() -> None:
    repo, conn, _ = _repo()
    count = await repo.upsert_entities([_seed_row()])
    assert count == 1
    query, params = conn.calls[0]
    assert "ON CONFLICT (entity_type, normalized_value) DO UPDATE" in query
    assert params[0] == "phone"
    assert params[1] == "0900000301"
    assert params[3] == "pending_verification"
    assert params[-1] is True


async def test_upsert_runs_all_rows_on_one_connection() -> None:
    repo, conn, pool = _repo()
    rows = [
        _seed_row(normalized_value="0900000301"),
        _seed_row(normalized_value="0900000302"),
        _seed_row(normalized_value="0900000303"),
    ]
    assert await repo.upsert_entities(rows) == 3
    assert len(conn.calls) == 3
    assert pool.opened == 1


async def test_upsert_with_no_rows_skips_database() -> None:
    repo, conn, pool = _repo()
    assert await repo.upsert_entities([]) == 0
    assert conn.calls == []
    assert pool.opened == 0


def test_seed_row_rejects_no_report_found_status() -> None:
    with pytest.raises(ValidationError):
        _seed_row(status=BlocklistStatus.NO_REPORT_FOUND)


def test_seed_row_rejects_non_sample_data() -> None:
    with pytest.raises(ValidationError):
        _seed_row(is_sample=False)


def test_seed_row_rejects_negative_report_count() -> None:
    with pytest.raises(ValidationError):
        _seed_row(report_count=-1)
