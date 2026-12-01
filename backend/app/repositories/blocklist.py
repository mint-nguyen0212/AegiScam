"""Repository Blocklist trên Postgres (T-06). Tra cứu theo cặp (entity_type, normalized_value).

Mọi truy vấn đều tham số hóa. Chỉ trả `campaign_id` khi campaign đang `approved`
(kiro.md §4 mục 6). Kết nối đồng bộ chạy trong thread, cùng lý do với repositories/reports.py.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Iterable, Sequence
from datetime import datetime
from typing import Any, Literal, Protocol, TypeVar

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.ai_enums import BlocklistStatus, EntityType

T = TypeVar("T")

BlocklistKey = tuple[EntityType, str]

# Thứ tự cột phải khớp với `_record_from_row`.
_LOOKUP_SQL = """
    SELECT b.entity_type, b.normalized_value, b.display_value, b.status, b.report_count,
           b.first_reported_at, b.last_reported_at, b.is_sample, c.id
    FROM blocklist_entities AS b
    JOIN unnest(%s::text[], %s::text[]) AS k(entity_type, normalized_value)
      ON b.entity_type = k.entity_type AND b.normalized_value = k.normalized_value
    LEFT JOIN campaigns AS c ON c.id = b.campaign_id AND c.status = 'approved'
"""

_CAMPAIGN_IDS_SQL = "SELECT id FROM campaigns WHERE id = ANY(%s)"

_UPSERT_SQL = """
    INSERT INTO blocklist_entities
        (entity_type, normalized_value, display_value, status, report_count,
         first_reported_at, last_reported_at, campaign_id, is_sample)
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    ON CONFLICT (entity_type, normalized_value) DO UPDATE SET
        display_value = EXCLUDED.display_value,
        status = EXCLUDED.status,
        report_count = EXCLUDED.report_count,
        first_reported_at = EXCLUDED.first_reported_at,
        last_reported_at = EXCLUDED.last_reported_at,
        campaign_id = EXCLUDED.campaign_id,
        is_sample = EXCLUDED.is_sample
"""


class _Connection(Protocol):
    def execute(self, query: str, params: Any = None) -> Any: ...


class ConnectionPool(Protocol):
    """Tập con của psycopg_pool.ConnectionPool: `connection()` là context manager có commit."""

    def connection(self) -> Any: ...


class BlocklistRecord(BaseModel):
    """Một dòng Blocklist đã đọc. `campaign_id` có giá trị chỉ khi campaign đã approved."""

    model_config = ConfigDict(extra="forbid")

    entity_type: EntityType
    normalized_value: str
    display_value: str
    status: BlocklistStatus
    report_count: int = Field(ge=0)
    first_reported_at: datetime | None = None
    last_reported_at: datetime | None = None
    campaign_id: str | None = None
    is_sample: bool


class SeedBlocklistRow(BaseModel):
    """Dòng nạp từ dữ liệu mẫu. Chỉ hai trạng thái có bản ghi; `no_report_found` là suy ra khi thiếu dòng."""

    model_config = ConfigDict(extra="forbid")

    entity_type: EntityType
    normalized_value: str = Field(min_length=1)
    display_value: str = Field(min_length=1)
    status: Literal[BlocklistStatus.REPORTED, BlocklistStatus.PENDING_VERIFICATION]
    report_count: int = Field(ge=0)
    first_reported_at: datetime | None = None
    last_reported_at: datetime | None = None
    campaign_id: str | None = None
    is_sample: Literal[True]


class BlocklistReader(Protocol):
    """Tập con repository mà `PgEntityLookup` cần. Dễ thay bằng fake trong test."""

    async def find_many(self, keys: Iterable[BlocklistKey]) -> dict[BlocklistKey, BlocklistRecord]: ...


def _record_from_row(row: tuple[Any, ...]) -> BlocklistRecord:
    entity_type, normalized, display, status, report_count, first, last, is_sample, campaign = row
    return BlocklistRecord(
        entity_type=EntityType(entity_type),
        normalized_value=normalized,
        display_value=display,
        status=BlocklistStatus(status),
        report_count=report_count,
        first_reported_at=first,
        last_reported_at=last,
        campaign_id=campaign,
        is_sample=is_sample,
    )


class PgBlocklistRepository:
    """Cài `BlocklistReader` trên pool psycopg đồng bộ, chạy trong thread."""

    def __init__(self, pool: ConnectionPool) -> None:
        self._pool = pool

    async def _run(self, job: Callable[[_Connection], T]) -> T:
        def _in_thread() -> T:
            with self._pool.connection() as conn:
                return job(conn)

        return await asyncio.to_thread(_in_thread)

    async def find_many(self, keys: Iterable[BlocklistKey]) -> dict[BlocklistKey, BlocklistRecord]:
        """Tra nhiều khóa trong một truy vấn. Khóa không có dòng thì không xuất hiện trong kết quả."""
        unique = sorted({(entity_type.value, value) for entity_type, value in keys})
        if not unique:
            return {}
        types = [entity_type for entity_type, _ in unique]
        values = [value for _, value in unique]

        def job(conn: _Connection) -> list[tuple[Any, ...]]:
            return conn.execute(_LOOKUP_SQL, (types, values)).fetchall()

        rows = await self._run(job)
        records = (_record_from_row(row) for row in rows)
        return {(record.entity_type, record.normalized_value): record for record in records}

    async def get(self, entity_type: EntityType, normalized_value: str) -> BlocklistRecord | None:
        key = (entity_type, normalized_value)
        return (await self.find_many([key])).get(key)

    async def existing_campaign_ids(self, ids: Iterable[str]) -> set[str]:
        unique = sorted(set(ids))
        if not unique:
            return set()

        def job(conn: _Connection) -> list[tuple[Any, ...]]:
            return conn.execute(_CAMPAIGN_IDS_SQL, (unique,)).fetchall()

        rows = await self._run(job)
        return {str(row[0]) for row in rows}

    async def upsert_entities(self, rows: Sequence[SeedBlocklistRow]) -> int:
        """Ghi dữ liệu mẫu theo khóa (entity_type, normalized_value). Chạy lại không tạo dòng trùng."""
        if not rows:
            return 0

        def job(conn: _Connection) -> None:
            for row in rows:
                conn.execute(
                    _UPSERT_SQL,
                    (
                        row.entity_type.value,
                        row.normalized_value,
                        row.display_value,
                        row.status.value,
                        row.report_count,
                        row.first_reported_at,
                        row.last_reported_at,
                        row.campaign_id,
                        row.is_sample,
                    ),
                )

        await self._run(job)
        return len(rows)
