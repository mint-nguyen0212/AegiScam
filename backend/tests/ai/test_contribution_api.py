"""POST /api/reports/{report_id}/contribute: consent, received, 409, 404 (B-11).

Store và reader là bản giả. Store thật (`PgContributionStore`) do T-12 cài, chưa merge.
"""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.ai.interfaces import StoredReport
from app.ai.privacy.contribution import DuplicateContributionError
from app.core.deps import get_contribution_store, get_report_reader
from app.main import create_app
from app.schemas.ai_enums import ReportStatus
from app.schemas.analysis import AnalysisResult
from app.schemas.contribution import AggregateKey, ContributionRecord

EXAMPLES = Path(__file__).resolve().parents[3] / "docs" / "contracts" / "examples"
RECEIVED_MESSAGE = json.loads((EXAMPLES / "contribute_response_received.json").read_text("utf-8"))[
    "message"
]
ACCEPT = {"consent": True, "region_code": None, "audience_group": "jobseeker"}
DECLINE = {"consent": False, "region_code": None, "audience_group": None}
NOT_FOUND_BODY = {
    "error": {"code": "report_not_found", "message": "Không tìm thấy báo cáo", "details": None}
}
# Các getter không được nằm trong chuỗi phụ thuộc của route đóng góp (kiro.md §4 mục 14).
FORBIDDEN_DEPENDENCIES = {
    "get_campaign_repository",
    "get_entity_lookup",
    "get_blocklist_repository",
    "get_pipeline",
    "get_report_store",
}


class FakeReportReader:
    def __init__(self) -> None:
        self.reports: dict[str, StoredReport] = {}

    async def get_report(self, report_id: str) -> StoredReport | None:
        return self.reports.get(report_id)


class FakeContributionStore:
    """Giữ bản ghi trong bộ nhớ. Trùng report_id thì ném lỗi, giống unique constraint của DB."""

    def __init__(self) -> None:
        self.records: list[ContributionRecord] = []
        self.method_calls: list[str] = []

    async def save_contribution(self, contribution: ContributionRecord) -> None:
        self.method_calls.append("save_contribution")
        if any(r.report_id == contribution.report_id for r in self.records):
            raise DuplicateContributionError(contribution.report_id)
        self.records.append(contribution)

    async def count_distinct_reporters(self, key: AggregateKey) -> int:
        self.method_calls.append("count_distinct_reporters")
        return 0


@pytest.fixture
def reader() -> FakeReportReader:
    return FakeReportReader()


@pytest.fixture
def store() -> FakeContributionStore:
    return FakeContributionStore()


@pytest.fixture
def app(reader: FakeReportReader, store: FakeContributionStore) -> FastAPI:
    application = create_app()
    application.dependency_overrides[get_report_reader] = lambda: reader
    application.dependency_overrides[get_contribution_store] = lambda: store
    return application


@pytest.fixture
def client(app: FastAPI) -> TestClient:
    return TestClient(app)


def _add_report(
    reader: FakeReportReader,
    status: ReportStatus = ReportStatus.COMPLETED,
) -> str:
    rid = str(uuid.uuid4())
    result = None
    if status == ReportStatus.COMPLETED:
        data = json.loads((EXAMPLES / "analysis_known_campaign.json").read_text("utf-8"))
        data["report_id"] = rid
        result = AnalysisResult.model_validate(data)
    reader.reports[rid] = StoredReport(
        report_id=rid,
        status=status,
        result=result,
        created_at=datetime(2026, 11, 28, 10, 0, tzinfo=UTC),
    )
    return rid


def _url(report_id: str) -> str:
    return f"/api/reports/{report_id}/contribute"


def _all_dependency_names(dependant: Any) -> set[str]:
    names: set[str] = set()
    for sub in dependant.dependencies:
        names.add(getattr(sub.call, "__name__", ""))
        names |= _all_dependency_names(sub)
    return names


def _find_routes(routes: Any, path: str) -> list[Any]:
    """FastAPI mới gói router include trong `_IncludedRouter`, nên duyệt đệ quy qua wrapper."""
    found: list[Any] = []
    for route in routes:
        if getattr(route, "path", None) == path:
            found.append(route)
        inner = getattr(route, "original_router", None)
        if inner is not None:
            found.extend(_find_routes(inner.routes, path))
    return found


def test_decline_returns_declined_and_writes_nothing(
    client: TestClient, reader: FakeReportReader, store: FakeContributionStore
) -> None:
    rid = _add_report(reader)
    response = client.post(_url(rid), json=DECLINE)
    assert response.status_code == 200
    assert response.json()["status"] == "declined"
    assert store.records == []
    assert store.method_calls == []


def test_decline_keeps_personal_analysis_available(
    client: TestClient, reader: FakeReportReader
) -> None:
    rid = _add_report(reader)
    client.post(_url(rid), json=DECLINE)
    stored = reader.reports[rid]
    assert stored.status == ReportStatus.COMPLETED
    assert stored.result is not None
    assert stored.result.report_id == rid


def test_accept_returns_received_and_stores_one_masked_record(
    client: TestClient, reader: FakeReportReader, store: FakeContributionStore
) -> None:
    rid = _add_report(reader)
    response = client.post(_url(rid), json=ACCEPT)
    assert response.status_code == 200
    assert response.json() == {"status": "received", "message": RECEIVED_MESSAGE}
    assert len(store.records) == 1
    record = store.records[0]
    assert record.report_id == rid
    assert record.consent is True
    assert record.audience_group == "jobseeker"
    assert record.region_code is None


def test_accept_touches_only_the_contribution_store(
    client: TestClient, reader: FakeReportReader, store: FakeContributionStore
) -> None:
    rid = _add_report(reader)
    client.post(_url(rid), json=ACCEPT)
    assert store.method_calls == ["save_contribution"]


def test_contribute_route_has_no_campaign_or_blocklist_dependency(app: FastAPI) -> None:
    routes = _find_routes(app.routes, "/api/reports/{report_id}/contribute")
    assert len(routes) == 1
    names = _all_dependency_names(routes[0].dependant)
    assert "get_report_reader" in names
    assert "get_contribution_store" in names
    assert names.isdisjoint(FORBIDDEN_DEPENDENCIES)


def test_second_accept_returns_409(
    client: TestClient, reader: FakeReportReader, store: FakeContributionStore
) -> None:
    rid = _add_report(reader)
    assert client.post(_url(rid), json=ACCEPT).status_code == 200
    response = client.post(_url(rid), json=ACCEPT)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "already_contributed"
    assert len(store.records) == 1


@pytest.mark.parametrize("status", [ReportStatus.PROCESSING, ReportStatus.FAILED])
@pytest.mark.parametrize("body", [ACCEPT, DECLINE])
def test_report_not_completed_returns_409_and_writes_nothing(
    client: TestClient,
    reader: FakeReportReader,
    store: FakeContributionStore,
    status: ReportStatus,
    body: dict[str, Any],
) -> None:
    rid = _add_report(reader, status=status)
    response = client.post(_url(rid), json=body)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "report_not_ready"
    assert store.records == []


def test_unknown_report_returns_404(client: TestClient) -> None:
    response = client.post(_url(str(uuid.uuid4())), json=ACCEPT)
    assert response.status_code == 404
    assert response.json() == NOT_FOUND_BODY


@pytest.mark.parametrize("bad_id", ["abc", "00000000-0000-0000-0000-00000000000Z"])
def test_malformed_report_id_returns_same_404(client: TestClient, bad_id: str) -> None:
    response = client.post(_url(bad_id), json=ACCEPT)
    assert response.status_code == 404
    assert response.json() == NOT_FOUND_BODY


@pytest.mark.parametrize("region", ["hn", "HN;DROP", "Hà Nội"])
def test_invalid_region_code_returns_422_and_writes_nothing(
    client: TestClient,
    reader: FakeReportReader,
    store: FakeContributionStore,
    region: str,
) -> None:
    rid = _add_report(reader)
    response = client.post(_url(rid), json={**ACCEPT, "region_code": region})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"
    assert store.records == []


def test_valid_region_code_is_stored(
    client: TestClient, reader: FakeReportReader, store: FakeContributionStore
) -> None:
    rid = _add_report(reader)
    response = client.post(_url(rid), json={**ACCEPT, "region_code": "HN"})
    assert response.status_code == 200
    assert store.records[0].region_code == "HN"


def test_openapi_lists_contribute_path() -> None:
    schema = TestClient(create_app()).get("/openapi.json").json()
    assert "/api/reports/{report_id}/contribute" in schema["paths"]
