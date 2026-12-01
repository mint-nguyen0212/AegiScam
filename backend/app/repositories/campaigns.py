"""Repository Ổ dịch trên Postgres (T-10, kiro.md §6, §8, D3, D4).

Cài Protocol `CampaignRepository` (`search_similar`, `get_campaigns`) và các truy vấn công khai
cho API Ổ dịch. Mọi truy vấn tham số hóa. Chỉ trả campaign `approved` (kiro.md §4 mục 6). Kết nối
đồng bộ chạy trong thread, cùng cách với repositories/blocklist.py.

`embedding_model` và `embedding_dim` là model và số chiều của vector ĐÃ LƯU trong
`campaign_embeddings`, không phải cấu hình hiện tại. Matcher so hai giá trị này với provider để
quyết định có so khớp vector hay bật `matching_unavailable` (D4). Nếu DB không có vector, hoặc có
nhiều hơn một model, `read_stored_embedding_spec` trả `("", 0)` để fail closed.
"""

from __future__ import annotations

import asyncio
import json
import math
from collections.abc import Callable, Sequence
from datetime import UTC, datetime, timedelta
from typing import Any, Final, Protocol, TypeVar

from pydantic import BaseModel, ConfigDict, Field

from app.ai.interfaces import CampaignCandidate
from app.schemas.ai_enums import AudienceGroup, CampaignStatus, EntityType, ScenarioFamily
from app.schemas.outbreaks import RelatedEntity, TimelineEvent

T = TypeVar("T")

# Số ngày ứng với từng khoảng thời gian của API. "all" không lọc theo thời gian.
PERIOD_DAYS: Final[dict[str, int | None]] = {"7d": 7, "30d": 30, "90d": 90, "all": None}

# Thứ tự cột phải khớp với `_public_from_row`.
_PUBLIC_COLUMNS: Final = """
    c.id, c.title, c.scenario_family, c.summary, c.first_seen, c.last_seen,
    c.report_count, c.distinct_reporters, c.audience_groups, c.psychological_tactics,
    c.indicators, c.timeline, c.requested_actions, c.is_sample
"""

# Thứ tự cột phải khớp với `_candidate_from_row` (7 cột đầu, cột similarity đứng sau).
_CANDIDATE_COLUMNS: Final = """
    c.id, c.title, c.scenario_family, c.summary, c.psychological_tactics,
    c.requested_actions, c.status
"""

# Cosine distance của pgvector là `<=>`. similarity = 1 - distance, giống bản bộ nhớ.
# Campaign cùng nhóm kịch bản được xếp trước (CASE), rồi mới đến độ gần. Chỉ vector đúng model và
# số chiều đang lưu mới được so sánh.
_SEARCH_SQL: Final = f"""
    SELECT {_CANDIDATE_COLUMNS}, 1 - (e.embedding <=> %s::vector) AS similarity
    FROM campaign_embeddings AS e
    JOIN campaigns AS c ON c.id = e.campaign_id
    WHERE c.status = 'approved' AND e.model = %s AND e.dim = %s
    ORDER BY CASE WHEN c.scenario_family = %s THEN 0 ELSE 1 END,
             e.embedding <=> %s::vector,
             c.id
    LIMIT %s
"""

_GET_CANDIDATES_SQL: Final = f"""
    SELECT {_CANDIDATE_COLUMNS}
    FROM campaigns AS c
    WHERE c.status = 'approved' AND c.id = ANY(%s)
"""

_DETAIL_SQL: Final = f"""
    SELECT {_PUBLIC_COLUMNS}
    FROM campaigns AS c
    WHERE c.status = 'approved' AND c.id = %s
"""

_RELATED_ENTITIES_SQL: Final = """
    SELECT entity_type, normalized_value
    FROM blocklist_entities
    WHERE campaign_id = %s
    ORDER BY entity_type, normalized_value
    LIMIT %s
"""

_STORED_SPEC_SQL: Final = """
    SELECT DISTINCT e.model, e.dim
    FROM campaign_embeddings AS e
    JOIN campaigns AS c ON c.id = e.campaign_id
    WHERE c.status = 'approved'
"""


class _Connection(Protocol):
    def execute(self, query: str, params: Any = None) -> Any: ...


class ConnectionPool(Protocol):
    """Tập con của psycopg_pool.ConnectionPool: `connection()` là context manager có commit."""

    def connection(self) -> Any: ...


class PublicCampaign(BaseModel):
    """Campaign đã duyệt, đủ trường để hiển thị danh sách và chi tiết. Không có khóa nội bộ."""

    model_config = ConfigDict(extra="forbid")

    id: str
    title: str
    scenario_family: ScenarioFamily
    summary: str
    first_seen: datetime
    last_seen: datetime
    report_count: int = Field(ge=0)
    distinct_reporters: int = Field(ge=0)
    audience_groups: list[AudienceGroup]
    psychological_tactics: list[str]
    indicators: list[str]
    timeline: list[TimelineEvent]
    requested_actions: list[str]
    is_sample: bool


class CampaignPage(BaseModel):
    """Một trang campaign công khai và tổng số dòng khớp bộ lọc."""

    model_config = ConfigDict(extra="forbid")

    items: list[PublicCampaign]
    total: int = Field(ge=0)


class CampaignDetailRecord(BaseModel):
    """Chi tiết campaign công khai kèm thực thể liên quan (đã chuẩn hóa, không kèm giá trị thô)."""

    model_config = ConfigDict(extra="forbid")

    campaign: PublicCampaign
    related_entities: list[RelatedEntity]


def _period_cutoff(period: str) -> datetime | None:
    if period not in PERIOD_DAYS:
        raise ValueError(f"period không hợp lệ: {period}")
    days = PERIOD_DAYS[period]
    if days is None:
        return None
    return datetime.now(UTC) - timedelta(days=days)


def _public_where(
    period: str,
    scenario: ScenarioFamily | None,
    group: AudienceGroup | None,
) -> tuple[str, list[Any]]:
    """Điều kiện WHERE của danh sách. Chỉ ghép các mẩu SQL cố định, giá trị đi qua tham số."""
    clauses = ["c.status = 'approved'"]
    params: list[Any] = []
    cutoff = _period_cutoff(period)
    if cutoff is not None:
        clauses.append("c.last_seen >= %s")
        params.append(cutoff)
    if scenario is not None:
        clauses.append("c.scenario_family = %s")
        params.append(scenario.value)
    if group is not None:
        clauses.append("c.audience_groups @> %s::jsonb")
        params.append(json.dumps([group.value]))
    return " AND ".join(clauses), params


def _vector_literal(vector: Sequence[float], dim: int) -> str:
    """Đổi vector thành chuỗi `[x,y,...]` để truyền như tham số và ép kiểu `::vector`."""
    if len(vector) != dim:
        raise ValueError("sai số chiều embedding")
    parts: list[str] = []
    for value in vector:
        number = float(value)
        if not math.isfinite(number):
            raise ValueError("vector chứa giá trị không hữu hạn")
        parts.append(repr(number))
    return "[" + ",".join(parts) + "]"


def _candidate_from_row(row: tuple[Any, ...], similarity: float | None) -> CampaignCandidate:
    campaign_id, title, family, summary, tactics, actions, status = row[:7]
    return CampaignCandidate(
        campaign_id=campaign_id,
        title=title,
        scenario_family=ScenarioFamily(family),
        summary=summary,
        similarity=similarity,
        psychological_tactics=list(tactics or []),
        requested_actions=list(actions or []),
        status=CampaignStatus(status),
    )


def _public_from_row(row: tuple[Any, ...]) -> PublicCampaign:
    (
        campaign_id,
        title,
        family,
        summary,
        first_seen,
        last_seen,
        report_count,
        distinct_reporters,
        audience_groups,
        tactics,
        indicators,
        timeline,
        requested_actions,
        is_sample,
    ) = row
    return PublicCampaign(
        id=campaign_id,
        title=title,
        scenario_family=ScenarioFamily(family),
        summary=summary,
        first_seen=first_seen,
        last_seen=last_seen,
        report_count=report_count,
        distinct_reporters=distinct_reporters,
        audience_groups=[AudienceGroup(group) for group in audience_groups or []],
        psychological_tactics=list(tactics or []),
        indicators=list(indicators or []),
        timeline=[TimelineEvent.model_validate(event) for event in timeline or []],
        requested_actions=list(requested_actions or []),
        is_sample=bool(is_sample),
    )


def read_stored_embedding_spec(pool: ConnectionPool) -> tuple[str, int]:
    """Đọc model và số chiều của vector đã lưu cho campaign approved.

    Đúng một cặp thì trả cặp đó. Không có vector, hoặc có nhiều hơn một cặp, thì trả
    `("", 0)`. Khi đó matcher không khớp được với model nào và bật `matching_unavailable`.
    """
    with pool.connection() as conn:
        rows = conn.execute(_STORED_SPEC_SQL).fetchall()
    if len(rows) != 1:
        return ("", 0)
    model, dim = rows[0]
    return str(model), int(dim)


class PgCampaignRepository:
    """Cài `CampaignRepository` và truy vấn công khai trên pool psycopg đồng bộ."""

    def __init__(self, pool: ConnectionPool, *, embedding_model: str, embedding_dim: int) -> None:
        self._pool = pool
        self.embedding_model = embedding_model
        self.embedding_dim = embedding_dim

    async def _run(self, job: Callable[[_Connection], T]) -> T:
        def _in_thread() -> T:
            with self._pool.connection() as conn:
                return job(conn)

        return await asyncio.to_thread(_in_thread)

    async def search_similar(
        self,
        embedding: list[float],
        scenario_family: str | None,
        limit: int,
    ) -> list[CampaignCandidate]:
        """Trả tối đa `limit` campaign approved theo độ gần giảm dần.

        Campaign cùng nhóm kịch bản (`scenario_family`) đứng trước các nhóm khác.
        """
        if limit <= 0:
            return []
        if len(embedding) != self.embedding_dim:
            raise ValueError("sai số chiều embedding")
        literal = _vector_literal(embedding, self.embedding_dim)
        if not any(embedding):
            return []
        if not self.embedding_model:
            # Không có vector nào được lưu. Không cần hỏi DB.
            return []
        params = (
            literal,
            self.embedding_model,
            self.embedding_dim,
            scenario_family or "",
            literal,
            limit,
        )

        def job(conn: _Connection) -> list[tuple[Any, ...]]:
            return conn.execute(_SEARCH_SQL, params).fetchall()

        rows = await self._run(job)
        return [_candidate_from_row(row, similarity=float(row[7])) for row in rows]

    async def get_campaigns(self, ids: list[str]) -> list[CampaignCandidate]:
        """Trả campaign approved theo thứ tự `ids`, bỏ trùng và bỏ mã không tồn tại."""
        if not ids:
            return []
        unique = list(dict.fromkeys(ids))

        def job(conn: _Connection) -> list[tuple[Any, ...]]:
            return conn.execute(_GET_CANDIDATES_SQL, (unique,)).fetchall()

        rows = await self._run(job)
        by_id = {row[0]: _candidate_from_row(row, similarity=None) for row in rows}
        return [by_id[campaign_id] for campaign_id in unique if campaign_id in by_id]

    async def list_public(
        self,
        *,
        period: str,
        scenario: ScenarioFamily | None,
        group: AudienceGroup | None,
        page: int,
        page_size: int,
    ) -> CampaignPage:
        """Danh sách campaign approved, lọc theo khoảng thời gian, kịch bản và nhóm đối tượng."""
        where, params = _public_where(period, scenario, group)
        count_sql = f"SELECT count(*) FROM campaigns AS c WHERE {where}"
        rows_sql = (
            f"SELECT {_PUBLIC_COLUMNS} FROM campaigns AS c WHERE {where} "
            "ORDER BY c.last_seen DESC NULLS LAST, c.id LIMIT %s OFFSET %s"
        )
        offset = (page - 1) * page_size

        def job(conn: _Connection) -> tuple[Any, list[tuple[Any, ...]]]:
            total_row = conn.execute(count_sql, params).fetchone()
            rows = conn.execute(rows_sql, [*params, page_size, offset]).fetchall()
            return total_row, rows

        total_row, rows = await self._run(job)
        total = int(total_row[0]) if total_row else 0
        return CampaignPage(items=[_public_from_row(row) for row in rows], total=total)

    async def get_public_detail(
        self, campaign_id: str, *, entity_limit: int = 10
    ) -> CampaignDetailRecord | None:
        """Chi tiết một campaign approved. Trả None nếu không tồn tại hoặc không công khai."""

        def job(conn: _Connection) -> tuple[tuple[Any, ...] | None, list[tuple[Any, ...]]]:
            row = conn.execute(_DETAIL_SQL, (campaign_id,)).fetchone()
            if row is None:
                return None, []
            entity_rows = conn.execute(
                _RELATED_ENTITIES_SQL, (campaign_id, entity_limit)
            ).fetchall()
            return row, entity_rows

        row, entity_rows = await self._run(job)
        if row is None:
            return None
        return CampaignDetailRecord(
            campaign=_public_from_row(row),
            related_entities=[
                RelatedEntity(type=EntityType(entity_type), normalized_value=value)
                for entity_type, value in entity_rows
            ],
        )
