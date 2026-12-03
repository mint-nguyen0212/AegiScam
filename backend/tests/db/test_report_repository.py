"""PgReportRepository với kết nối giả: kiểm tra SQL tham số hóa, UUID sai và ánh xạ dữ liệu."""

from __future__ import annotations

import json
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from app.ai.interfaces import StoredReport
from app.repositories.reports import PgReportRepository
from app.schemas.ai_enums import EvidenceKind, ReportStatus
from app.schemas.analysis import AnalysisResult
from app.schemas.errors import ErrorBody

EXAMPLE_RESULT = Path(__file__).resolve().parents[3] / "docs" / "contracts" / "examples"


class _Cursor:
    def __init__(self, rows: list[tuple[Any, ...]]) -> None:
        self._rows = rows

    def fetchone(self):
        return self._rows[0] if self._rows else None

    def fetchall(self):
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
    def connection(self):
        self.opened += 1
        yield self.conn


def _repo(
    responses: list[list[tuple[Any, ...]]] | None = None,
) -> tuple[PgReportRepository, FakeConn]:
    conn = FakeConn(responses)
    return PgReportRepository(FakePool(conn)), conn


def _example_result() -> AnalysisResult:
    data = json.loads((EXAMPLE_RESULT / "analysis_legitimate.json").read_text(encoding="utf-8"))
    return AnalysisResult.model_validate(data)


REPORT_ID = "5f0c8e2d-1b6a-4d97-8e34-9a2c7d6b0f15"


async def test_create_report_inserts_processing_and_returns_id() -> None:
    repo, conn = _repo([[("11111111-1111-4111-8111-111111111111",)]])

    report_id = await repo.create_report()

    assert report_id == "11111111-1111-4111-8111-111111111111"
    query, params = conn.calls[0]
    assert "INSERT INTO reports" in query
    assert params == (ReportStatus.PROCESSING.value,)


async def test_add_evidence_image_requires_storage_path() -> None:
    repo, conn = _repo()
    with pytest.raises(ValueError, match="storage_path"):
        await repo.add_evidence(REPORT_ID, kind=EvidenceKind.IMAGE, position=0)
    assert conn.calls == []


async def test_add_evidence_passes_values_as_parameters() -> None:
    repo, conn = _repo([[("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",)]])

    await repo.add_evidence(
        REPORT_ID,
        kind=EvidenceKind.TEXT,
        position=0,
        text_content="nội dung đã che",
    )

    query, params = conn.calls[0]
    assert "VALUES (%s, %s, %s, %s, %s, %s, %s, COALESCE(%s::uuid, gen_random_uuid()))" in query
    assert "nội dung đã che" not in query
    assert params[1] == "text" and params[2] == 0


async def test_invalid_uuid_never_reaches_database() -> None:
    repo, conn = _repo()
    malicious = "x'; DROP TABLE reports; --"

    assert await repo.get_report(malicious) is None
    assert await repo.list_evidences(malicious) == []
    with pytest.raises(ValueError):
        await repo.set_processing(malicious)
    assert conn.calls == []


async def test_get_report_returns_none_when_missing() -> None:
    repo, _ = _repo([[]])
    assert await repo.get_report(REPORT_ID) is None


async def test_get_report_maps_completed_row() -> None:
    result = _example_result()
    created = datetime(2026, 11, 30, 9, 0, tzinfo=UTC)
    row = (result.report_id, "completed", result.model_dump(mode="json"), created)
    repo, conn = _repo([[row]])

    stored = await repo.get_report(result.report_id)

    assert isinstance(stored, StoredReport)
    assert stored.status == ReportStatus.COMPLETED
    assert stored.result is not None
    assert stored.result.analysis_status == result.analysis_status
    assert stored.created_at == created
    assert conn.calls[0][1] == (result.report_id,)


async def test_set_completed_rejects_mismatched_report_id() -> None:
    result = _example_result()
    repo, conn = _repo()
    other = "22222222-2222-4222-8222-222222222222"
    with pytest.raises(ValueError, match="trùng report_id"):
        await repo.set_completed(other, result)
    assert conn.calls == []


async def test_set_failed_stores_error_body_only() -> None:
    repo, conn = _repo()
    error = ErrorBody(code="analysis_timeout", message="Phân tích quá thời gian cho phép.")

    await repo.set_failed(REPORT_ID, error)

    query, params = conn.calls[0]
    assert "UPDATE reports" in query
    assert params[0] == ReportStatus.FAILED.value
    assert params[1] is None  # không lưu kết quả khi thất bại
    assert params[2].obj == error.model_dump(mode="json")


async def test_list_expired_passes_now_and_limit() -> None:
    now = datetime(2026, 12, 1, tzinfo=UTC)
    repo, conn = _repo([[(REPORT_ID, ["p/1.jpg", "p/2.png"])]])

    expired = await repo.list_expired(now, 50)

    assert expired[0].report_id == REPORT_ID
    assert expired[0].storage_paths == ["p/1.jpg", "p/2.png"]
    assert conn.calls[0][1] == (now, 50)


async def test_list_expired_rejects_non_positive_limit() -> None:
    repo, _ = _repo()
    with pytest.raises(ValueError):
        await repo.list_expired(datetime(2026, 12, 1, tzinfo=UTC), 0)


async def test_delete_report_uses_parameter() -> None:
    repo, conn = _repo()
    await repo.delete_report(REPORT_ID)
    assert conn.calls[0] == ("DELETE FROM reports WHERE id = %s", (REPORT_ID,))
