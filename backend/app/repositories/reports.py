"""Repository báo cáo trên Postgres (T-04). Cài Protocol `ReportReader` của interfaces.py.

Mọi truy vấn đều tham số hóa. Kết nối lấy từ pool đồng bộ của psycopg. Các hàm async chạy
truy vấn trong thread. Lý do: psycopg async không chạy trên ProactorEventLoop mặc định của
Windows (xem app/core/db.py).
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import Callable
from datetime import datetime
from typing import Any, Protocol, TypeVar

from psycopg.types.json import Jsonb
from pydantic import BaseModel

from app.ai.interfaces import StoredReport
from app.schemas.ai_enums import EvidenceKind, ReportStatus
from app.schemas.analysis import AnalysisResult
from app.schemas.errors import ErrorBody

T = TypeVar("T")


class _Connection(Protocol):
    def execute(self, query: str, params: Any = None) -> Any: ...


class ConnectionPool(Protocol):
    """Tập con của psycopg_pool.ConnectionPool: `connection()` là context manager có commit."""

    def connection(self) -> Any: ...


class EvidenceRecord(BaseModel):
    evidence_id: str
    report_id: str
    kind: EvidenceKind
    position: int
    storage_path: str | None = None
    mime: str | None = None
    text_content: str | None = None
    quality: str | None = None


class ExpiredReport(BaseModel):
    report_id: str
    storage_paths: list[str]


class ReportDetail(BaseModel):
    """Toàn bộ trạng thái một báo cáo để API trả GET. Khác StoredReport ở chỗ có cả `error`."""

    report_id: str
    status: ReportStatus
    created_at: datetime
    result: AnalysisResult | None = None
    error: ErrorBody | None = None


def _parse_uuid(value: str) -> str | None:
    """Trả về UUID chuẩn hóa, hoặc None nếu không phải UUID. Không đưa chuỗi sai xuống DB."""
    try:
        return str(uuid.UUID(value))
    except (ValueError, TypeError, AttributeError):
        return None


class PgReportRepository:
    def __init__(self, pool: ConnectionPool) -> None:
        self._pool = pool

    async def _run(self, job: Callable[[_Connection], T]) -> T:
        def _in_thread() -> T:
            with self._pool.connection() as conn:
                return job(conn)

        return await asyncio.to_thread(_in_thread)

    async def create_report(self) -> str:
        """Tạo report ở trạng thái processing. Trả về report_id (UUID do DB sinh)."""

        def job(conn: _Connection) -> str:
            row = conn.execute(
                "INSERT INTO reports (status) VALUES (%s) RETURNING id::text",
                (ReportStatus.PROCESSING.value,),
            ).fetchone()
            return str(row[0])

        return await self._run(job)

    async def add_evidence(
        self,
        report_id: str,
        *,
        kind: EvidenceKind,
        position: int,
        storage_path: str | None = None,
        mime: str | None = None,
        text_content: str | None = None,
        quality: str | None = None,
        evidence_id: str | None = None,
    ) -> str:
        """Thêm bằng chứng. `evidence_id` (tùy chọn) đặt id dòng để khớp đường dẫn Storage."""
        rid = _parse_uuid(report_id)
        if rid is None:
            raise ValueError("report_id không phải UUID")
        if kind == EvidenceKind.IMAGE and not storage_path:
            raise ValueError("bằng chứng ảnh cần storage_path")
        eid: str | None = None
        if evidence_id is not None:
            eid = _parse_uuid(evidence_id)
            if eid is None:
                raise ValueError("evidence_id không phải UUID")

        def job(conn: _Connection) -> str:
            row = conn.execute(
                """
                INSERT INTO evidences
                    (report_id, kind, position, storage_path, mime, text_content, quality, id)
                VALUES (%s, %s, %s, %s, %s, %s, %s, COALESCE(%s::uuid, gen_random_uuid()))
                RETURNING id::text
                """,
                (rid, kind.value, position, storage_path, mime, text_content, quality, eid),
            ).fetchone()
            return str(row[0])

        return await self._run(job)

    async def list_evidences(self, report_id: str) -> list[EvidenceRecord]:
        rid = _parse_uuid(report_id)
        if rid is None:
            return []

        def job(conn: _Connection) -> list[EvidenceRecord]:
            rows = conn.execute(
                """
                SELECT id::text, report_id::text, kind, position,
                       storage_path, mime, text_content, quality
                FROM evidences
                WHERE report_id = %s
                ORDER BY position
                """,
                (rid,),
            ).fetchall()
            return [
                EvidenceRecord(
                    evidence_id=r[0],
                    report_id=r[1],
                    kind=EvidenceKind(r[2]),
                    position=r[3],
                    storage_path=r[4],
                    mime=r[5],
                    text_content=r[6],
                    quality=r[7],
                )
                for r in rows
            ]

        return await self._run(job)

    async def set_processing(self, report_id: str) -> None:
        await self._update_status(report_id, ReportStatus.PROCESSING, None, None)

    async def set_completed(self, report_id: str, result: AnalysisResult) -> None:
        if result.report_id != report_id:
            raise ValueError("result.report_id phải trùng report_id")
        payload = Jsonb(result.model_dump(mode="json"))
        await self._update_status(report_id, ReportStatus.COMPLETED, payload, None)

    async def set_failed(self, report_id: str, error: ErrorBody) -> None:
        payload = Jsonb(error.model_dump(mode="json"))
        await self._update_status(report_id, ReportStatus.FAILED, None, payload)

    async def complete_report(self, report_id: str, result: AnalysisResult) -> None:
        """Ghi kết quả thành công trong MỘT transaction: báo cáo, thực thể và liên kết campaign.

        Chỉ thực thể `role="suspect"` được lưu (D2). Liên kết campaign chỉ ghi cho campaign có
        thật trong bảng `campaigns`, nên kết quả không kéo theo lỗi khóa ngoại.
        """
        rid = _parse_uuid(report_id)
        if rid is None:
            raise ValueError("report_id không phải UUID")
        if result.report_id != report_id:
            raise ValueError("result.report_id phải trùng report_id")
        payload = Jsonb(result.model_dump(mode="json"))
        suspects = [e for e in result.entities if e.role == "suspect"]

        def job(conn: _Connection) -> None:
            conn.execute(
                "UPDATE reports SET status = %s, analysis_result = %s, error = NULL WHERE id = %s",
                (ReportStatus.COMPLETED.value, payload, rid),
            )
            for entity in suspects:
                conn.execute(
                    """
                    INSERT INTO extracted_entities (report_id, entity_type, normalized_value, role)
                    VALUES (%s, %s, %s, 'suspect')
                    """,
                    (rid, entity.type.value, entity.normalized_value),
                )
            for match in result.matched_campaigns:
                conn.execute(
                    """
                    INSERT INTO campaign_reports (campaign_id, report_id, similarity, basis)
                    SELECT c.id, %s, %s, %s FROM campaigns c WHERE c.id = %s
                    ON CONFLICT (campaign_id, report_id) DO NOTHING
                    """,
                    (rid, match.similarity, Jsonb(match.match_basis), match.campaign_id),
                )

        await self._run(job)

    async def _update_status(
        self,
        report_id: str,
        status: ReportStatus,
        result_payload: Jsonb | None,
        error_payload: Jsonb | None,
    ) -> None:
        rid = _parse_uuid(report_id)
        if rid is None:
            raise ValueError("report_id không phải UUID")

        def job(conn: _Connection) -> None:
            conn.execute(
                """
                UPDATE reports
                SET status = %s, analysis_result = %s, error = %s
                WHERE id = %s
                """,
                (status.value, result_payload, error_payload, rid),
            )

        await self._run(job)

    async def get_report(self, report_id: str) -> StoredReport | None:
        """Cài `ReportReader.get_report`. UUID sai hoặc không có báo cáo đều trả None (D7)."""
        rid = _parse_uuid(report_id)
        if rid is None:
            return None

        def job(conn: _Connection) -> tuple[Any, ...] | None:
            return conn.execute(
                "SELECT id::text, status, analysis_result, created_at FROM reports WHERE id = %s",
                (rid,),
            ).fetchone()

        row = await self._run(job)
        if row is None:
            return None
        report_id_value, status, result_json, created_at = row
        result = AnalysisResult.model_validate(result_json) if result_json else None
        return StoredReport(
            report_id=report_id_value,
            status=ReportStatus(status),
            result=result,
            created_at=_as_datetime(created_at),
        )

    async def get_report_detail(self, report_id: str) -> ReportDetail | None:
        """Trả trạng thái đầy đủ (kèm lỗi) cho GET. UUID sai hoặc không có báo cáo đều trả None."""
        rid = _parse_uuid(report_id)
        if rid is None:
            return None

        def job(conn: _Connection) -> tuple[Any, ...] | None:
            return conn.execute(
                """
                SELECT id::text, status, analysis_result, error, created_at
                FROM reports WHERE id = %s
                """,
                (rid,),
            ).fetchone()

        row = await self._run(job)
        if row is None:
            return None
        report_id_value, status, result_json, error_json, created_at = row
        return ReportDetail(
            report_id=report_id_value,
            status=ReportStatus(status),
            created_at=_as_datetime(created_at),
            result=AnalysisResult.model_validate(result_json) if result_json else None,
            error=ErrorBody.model_validate(error_json) if error_json else None,
        )

    async def list_expired(self, now: datetime, limit: int) -> list[ExpiredReport]:
        """Report có expires_at trước `now`, kèm đường dẫn ảnh cần xóa trong Storage."""
        if limit < 1:
            raise ValueError("limit phải lớn hơn 0")

        def job(conn: _Connection) -> list[tuple[Any, ...]]:
            return conn.execute(
                """
                SELECT r.id::text,
                       COALESCE(
                           array_agg(e.storage_path) FILTER (WHERE e.storage_path IS NOT NULL),
                           '{}'
                       )
                FROM reports r
                LEFT JOIN evidences e ON e.report_id = r.id
                WHERE r.expires_at < %s
                GROUP BY r.id
                ORDER BY r.expires_at
                LIMIT %s
                """,
                (now, limit),
            ).fetchall()

        rows = await self._run(job)
        return [ExpiredReport(report_id=r[0], storage_paths=list(r[1] or [])) for r in rows]

    async def delete_report(self, report_id: str) -> None:
        """Xóa report. Evidence, thực thể và liên kết campaign bị xóa theo CASCADE.
        contributions và chat_sessions giữ lại, chỉ đặt report_id = NULL.
        """
        rid = _parse_uuid(report_id)
        if rid is None:
            raise ValueError("report_id không phải UUID")

        def job(conn: _Connection) -> None:
            conn.execute("DELETE FROM reports WHERE id = %s", (rid,))

        await self._run(job)


def _as_datetime(value: Any) -> datetime:
    if isinstance(value, datetime):
        return value
    raise TypeError("created_at phải là datetime")
