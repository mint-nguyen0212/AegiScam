"""Method repository thêm cho T-05: complete_report, get_report_detail, add_evidence(id).

Kết nối giả ghi lại SQL và tham số. Không kết nối Postgres.
"""

from __future__ import annotations

import json
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from psycopg.types.json import Jsonb

from app.repositories.reports import PgReportRepository
from app.schemas.ai_enums import EvidenceKind, ReportStatus
from app.schemas.analysis import AnalysisResult
from app.schemas.errors import ErrorBody

EXAMPLES = Path(__file__).resolve().parents[3] / "docs" / "contracts" / "examples"
REPORT_ID = "5f0c8e2d-1b6a-4d97-8e34-9a2c7d6b0f15"
EVIDENCE_ID = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"


class _Cursor:
    def __init__(self, rows: list[tuple[Any, ...]]) -> None:
        self._rows = rows

    def fetchone(self) -> tuple[Any, ...] | None:
        return self._rows[0] if self._rows else None


class _Conn:
    def __init__(self, responses: list[list[tuple[Any, ...]]] | None = None) -> None:
        self.calls: list[tuple[str, Any]] = []
        self._responses = list(responses or [])

    def execute(self, query: str, params: Any = None) -> _Cursor:
        self.calls.append((query, params))
        rows = self._responses.pop(0) if self._responses else []
        return _Cursor(rows)


class _Pool:
    def __init__(self, conn: _Conn) -> None:
        self._conn = conn

    @contextmanager
    def connection(self):
        yield self._conn


def _repo(responses: list[list[tuple[Any, ...]]] | None = None) -> tuple[PgReportRepository, _Conn]:
    conn = _Conn(responses)
    return PgReportRepository(_Pool(conn)), conn


def _result(report_id: str = REPORT_ID) -> AnalysisResult:
    data = json.loads((EXAMPLES / "analysis_known_campaign.json").read_text(encoding="utf-8"))
    data["report_id"] = report_id
    return AnalysisResult.model_validate(data)


async def test_complete_report_writes_report_suspect_entities_and_known_campaigns() -> None:
    repo, conn = _repo()
    result = _result()
    await repo.complete_report(REPORT_ID, result)

    statements = [q for q, _ in conn.calls]
    assert statements[0].lstrip().startswith("UPDATE reports")
    suspect_count = sum(1 for e in result.entities if e.role == "suspect")
    entity_inserts = [q for q in statements if "INSERT INTO extracted_entities" in q]
    assert len(entity_inserts) == suspect_count == 2
    assert any("INSERT INTO campaign_reports" in q for q in statements)

    update_params = conn.calls[0][1]
    assert update_params[0] == ReportStatus.COMPLETED.value
    assert isinstance(update_params[1], Jsonb)


async def test_complete_report_skips_non_suspect_entities() -> None:
    repo, conn = _repo()
    result = _result()
    other = result.entities[0].model_copy(
        update={"role": "other", "normalized_value": "0912345678"}
    )
    mixed = result.model_copy(update={"entities": [other, *result.entities]})
    await repo.complete_report(REPORT_ID, mixed)

    written = [p for q, p in conn.calls if "INSERT INTO extracted_entities" in q]
    assert len(written) == 2
    written_values = {p[2] for p in written}
    assert "0912345678" not in written_values
    assert written_values == {e.normalized_value for e in result.entities}


async def test_complete_report_campaign_link_only_inserts_existing_campaigns() -> None:
    repo, conn = _repo()
    await repo.complete_report(REPORT_ID, _result())

    campaign_queries = [q for q, _ in conn.calls if "campaign_reports" in q]
    assert campaign_queries
    # Chỉ ghi khi campaign có trong bảng campaigns, nên không lỗi khóa ngoại với campaign chưa seed.
    assert all("FROM campaigns c WHERE c.id" in q for q in campaign_queries)
    assert all("ON CONFLICT (campaign_id, report_id) DO NOTHING" in q for q in campaign_queries)


async def test_complete_report_rejects_mismatched_report_before_any_sql() -> None:
    repo, conn = _repo()
    with pytest.raises(ValueError, match="trùng"):
        await repo.complete_report(REPORT_ID, _result("11111111-1111-4111-8111-111111111111"))
    assert conn.calls == []


async def test_complete_report_rejects_invalid_uuid_before_any_sql() -> None:
    repo, conn = _repo()
    bad = _result("not-a-uuid")
    with pytest.raises(ValueError):
        await repo.complete_report("not-a-uuid", bad)
    assert conn.calls == []


async def test_add_evidence_accepts_explicit_evidence_id_for_storage_path_match() -> None:
    repo, conn = _repo([[(EVIDENCE_ID,)]])
    returned = await repo.add_evidence(
        REPORT_ID,
        kind=EvidenceKind.IMAGE,
        position=1,
        storage_path=f"{REPORT_ID}/{EVIDENCE_ID}.jpg",
        mime="image/jpeg",
        evidence_id=EVIDENCE_ID,
    )
    assert returned == EVIDENCE_ID
    query, params = conn.calls[0]
    assert "COALESCE(%s::uuid, gen_random_uuid())" in query
    assert params[-1] == EVIDENCE_ID


async def test_add_evidence_rejects_invalid_evidence_id_before_sql() -> None:
    repo, conn = _repo()
    with pytest.raises(ValueError, match="evidence_id"):
        await repo.add_evidence(
            REPORT_ID, kind=EvidenceKind.TEXT, position=0, evidence_id="'; DROP TABLE x;--"
        )
    assert conn.calls == []


async def test_get_report_detail_maps_failed_error_and_no_result() -> None:
    created = datetime(2026, 11, 28, 9, 0, tzinfo=UTC)
    error = ErrorBody(code="analysis_timeout", message="Phân tích quá 90 giây. Vui lòng thử lại.")
    row = (REPORT_ID, "failed", None, error.model_dump(mode="json"), created)
    repo, _ = _repo([[row]])

    detail = await repo.get_report_detail(REPORT_ID)

    assert detail is not None
    assert detail.status == ReportStatus.FAILED
    assert detail.result is None
    assert detail.error == error


async def test_get_report_detail_maps_completed_result() -> None:
    created = datetime(2026, 11, 28, 9, 0, tzinfo=UTC)
    result = _result()
    row = (REPORT_ID, "completed", result.model_dump(mode="json"), None, created)
    repo, _ = _repo([[row]])

    detail = await repo.get_report_detail(REPORT_ID)

    assert detail is not None
    assert detail.result == result
    assert detail.error is None


async def test_get_report_detail_returns_none_for_bad_uuid_without_sql() -> None:
    repo, conn = _repo()
    assert await repo.get_report_detail("x'; DROP TABLE reports; --") is None
    assert conn.calls == []


async def test_get_report_detail_returns_none_when_missing() -> None:
    repo, _ = _repo([[]])
    assert await repo.get_report_detail(REPORT_ID) is None
