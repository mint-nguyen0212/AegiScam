"""Đường ghi thống kê theo chiến dịch (T-13, D12): băm token, gắn campaign, thông báo phản hồi.

Store và reader là bản giả. Không dùng DB thật.
"""

from __future__ import annotations

import hashlib
import json
import logging
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.ai.decision.config import MIN_CONFIDENCE
from app.ai.interfaces import StoredReport
from app.ai.privacy.contribution import (
    DuplicateContributionError,
    build_contribution,
    is_countable,
    resolve_campaign_id,
)
from app.ai.privacy.reporter import hash_reporter_token
from app.api.contribution import DECLINED_MESSAGE, RECEIVED_MESSAGE, RECEIVED_STATS_MESSAGE
from app.core.config import Settings
from app.core.deps import get_contribution_store, get_report_reader, get_settings
from app.main import create_app
from app.schemas.ai_enums import ReportStatus
from app.schemas.analysis import AnalysisResult
from app.schemas.contribution import AggregateKey, ContributeRequest, ContributionRecord

EXAMPLES = Path(__file__).resolve().parents[3] / "docs" / "contracts" / "examples"
TOKEN = "00000000-0000-4000-8000-000000000001"
OTHER_TOKEN = "00000000-0000-4000-8000-000000000002"
PEPPER = "pepper-thu-nghiem"
CAMPAIGN_A = "cv-don-hang-nhanh"
CAMPAIGN_B = "cv-viec-nhe-luong-cao"


def _match(campaign_id: str) -> dict[str, Any]:
    return {
        "campaign_id": campaign_id,
        "title": f"Chiến dịch {campaign_id} (dữ liệu mẫu)",
        "similarity": 0.8,
    }


def _result_data(report_id: str, **updates: Any) -> dict[str, Any]:
    data = json.loads((EXAMPLES / "analysis_known_campaign.json").read_text("utf-8"))
    data["report_id"] = report_id
    data["model_info"] = {
        "provider": "openrouter",
        "model_id": "google/gemini-3.1-flash-lite",
        "mode": "real",
        "is_stub": False,
    }
    data.update(updates)
    return data


def _result(**updates: Any) -> AnalysisResult:
    return AnalysisResult.model_validate(_result_data(str(uuid.uuid4()), **updates))


def _stored(**updates: Any) -> StoredReport:
    rid = str(uuid.uuid4())
    return StoredReport(
        report_id=rid,
        status=ReportStatus.COMPLETED,
        result=AnalysisResult.model_validate(_result_data(rid, **updates)),
        created_at=datetime(2026, 12, 2, 10, 0, tzinfo=UTC),
    )


def _request(**fields: Any) -> ContributeRequest:
    data: dict[str, Any] = {"consent": True, "region_code": "29"}
    data.update(fields)
    return ContributeRequest(**data)


# --- hash_reporter_token ---


def test_hash_is_sha256_hex_of_pepper_colon_token() -> None:
    expected = hashlib.sha256(f"{PEPPER}:{TOKEN}".encode()).hexdigest()
    assert hash_reporter_token(TOKEN, PEPPER) == expected
    assert len(expected) == 64
    assert expected == expected.lower()


@pytest.mark.parametrize("pepper", [None, ""])
def test_hash_without_pepper_uses_empty_prefix(pepper: str | None) -> None:
    assert hash_reporter_token(TOKEN, pepper) == hashlib.sha256(f":{TOKEN}".encode()).hexdigest()


def test_different_pepper_or_token_gives_different_hash() -> None:
    base = hash_reporter_token(TOKEN, PEPPER)
    assert hash_reporter_token(TOKEN, "pepper-khac") != base
    assert hash_reporter_token(OTHER_TOKEN, PEPPER) != base
    assert hash_reporter_token(TOKEN, PEPPER) == base


# --- resolve_campaign_id ---


def test_eligible_result_gets_first_matched_campaign() -> None:
    result = _result(
        analysis_status="known_campaign",
        confidence=0.88,
        matched_campaigns=[_match(CAMPAIGN_A), _match(CAMPAIGN_B)],
    )
    assert resolve_campaign_id(result) == CAMPAIGN_A


def test_known_campaign_variant_is_eligible() -> None:
    result = _result(
        analysis_status="known_campaign_variant", matched_campaigns=[_match(CAMPAIGN_B)]
    )
    assert resolve_campaign_id(result) == CAMPAIGN_B


def test_stub_result_gets_no_campaign() -> None:
    result = _result(
        model_info={
            "provider": "stub",
            "model_id": "stub",
            "mode": "stub",
            "is_stub": True,
        }
    )
    assert resolve_campaign_id(result) is None


def test_confidence_threshold_boundaries() -> None:
    assert resolve_campaign_id(_result(confidence=MIN_CONFIDENCE)) == CAMPAIGN_A
    assert resolve_campaign_id(_result(confidence=0.49)) is None


def test_no_matched_campaign_gets_none() -> None:
    # Mô hình dữ liệu chặn known_campaign* không có match, nên dùng novel_candidate.
    result = _result(analysis_status="novel_candidate", matched_campaigns=[], confidence=0.9)
    assert resolve_campaign_id(result) is None


@pytest.mark.parametrize("status", ["novel_candidate", "insufficient_evidence"])
def test_non_campaign_status_gets_none_even_with_match(status: str) -> None:
    fields: dict[str, Any] = {
        "analysis_status": status,
        "confidence": 0.9,
        "matched_campaigns": [_match(CAMPAIGN_A)],
    }
    if status == "insufficient_evidence":
        fields.update(scenario_family="none_detected", risk_level="low")
    assert resolve_campaign_id(_result(**fields)) is None


# --- build_contribution ---


def test_stats_consent_with_token_sets_hash_campaign_and_not_sample() -> None:
    record = build_contribution(
        _stored(),
        _request(stats_consent=True, reporter_token=TOKEN),
        reporter_pepper=PEPPER,
    )
    assert record is not None
    assert record.stats_consent is True
    assert record.reporter_hash == hash_reporter_token(TOKEN, PEPPER)
    assert record.campaign_id == CAMPAIGN_A
    assert record.is_sample is False
    assert is_countable(record) is True


def test_without_stats_consent_record_has_no_stats_flag_and_no_hash() -> None:
    record = build_contribution(
        _stored(),
        _request(stats_consent=False, reporter_token=TOKEN),
        reporter_pepper=PEPPER,
    )
    assert record is not None
    assert record.stats_consent is False
    assert record.reporter_hash is None
    assert is_countable(record) is False


def test_stats_consent_without_token_is_not_countable() -> None:
    record = build_contribution(_stored(), _request(stats_consent=True))
    assert record is not None
    assert record.stats_consent is True
    assert record.reporter_hash is None
    assert is_countable(record) is False


def test_missing_region_is_stored_but_not_countable() -> None:
    record = build_contribution(
        _stored(),
        _request(region_code=None, stats_consent=True, reporter_token=TOKEN),
    )
    assert record is not None
    assert record.region_code is None
    assert is_countable(record) is False


def test_stub_report_is_not_countable() -> None:
    stub = {"provider": "stub", "model_id": "stub", "mode": "stub", "is_stub": True}
    record = build_contribution(
        _stored(model_info=stub),
        _request(stats_consent=True, reporter_token=TOKEN),
    )
    assert record is not None
    assert record.campaign_id is None
    assert is_countable(record) is False


def test_decline_writes_nothing_even_with_stats_fields() -> None:
    request = ContributeRequest(consent=False, stats_consent=True, reporter_token=TOKEN)
    assert build_contribution(_stored(), request, reporter_pepper=PEPPER) is None


def test_raw_token_is_not_anywhere_in_record() -> None:
    record = build_contribution(
        _stored(),
        _request(stats_consent=True, reporter_token=TOKEN),
        reporter_pepper=PEPPER,
    )
    assert record is not None
    assert TOKEN not in record.model_dump_json()


# --- API: thông báo, log, cấu hình pepper ---


class FakeReportReader:
    def __init__(self) -> None:
        self.reports: dict[str, StoredReport] = {}

    async def get_report(self, report_id: str) -> StoredReport | None:
        return self.reports.get(report_id)


class FakeContributionStore:
    def __init__(self) -> None:
        self.records: list[ContributionRecord] = []

    async def save_contribution(self, contribution: ContributionRecord) -> None:
        if any(r.report_id == contribution.report_id for r in self.records):
            raise DuplicateContributionError(contribution.report_id)
        self.records.append(contribution)

    async def count_distinct_reporters(self, key: AggregateKey) -> int:
        return 0


@pytest.fixture
def reader() -> FakeReportReader:
    return FakeReportReader()


@pytest.fixture
def store() -> FakeContributionStore:
    return FakeContributionStore()


@pytest.fixture
def client(reader: FakeReportReader, store: FakeContributionStore) -> TestClient:
    app: FastAPI = create_app()
    app.dependency_overrides[get_report_reader] = lambda: reader
    app.dependency_overrides[get_contribution_store] = lambda: store
    app.dependency_overrides[get_settings] = lambda: Settings(
        _env_file=None, REPORTER_HASH_PEPPER=SecretStr(PEPPER)
    )
    return TestClient(app)


def _post(
    client: TestClient, reader: FakeReportReader, body: dict[str, Any], **report_updates: Any
) -> tuple[Any, str]:
    report = _stored(**report_updates)
    reader.reports[report.report_id] = report
    return client.post(f"/api/reports/{report.report_id}/contribute", json=body), report.report_id


def test_message_constants_are_the_agreed_text() -> None:
    assert RECEIVED_MESSAGE == (
        "Đã tiếp nhận đóng góp. Dữ liệu chưa được xác minh và không được dùng cho thống kê "
        "công khai."
    )
    assert RECEIVED_STATS_MESSAGE == (
        "Đã tiếp nhận đóng góp. Đóng góp này có thể được tính vào thống kê tổng hợp công khai theo "
        "chiến dịch và tỉnh/thành, chỉ hiển thị khi có ít nhất 5 người báo cáo khác nhau. "
        "Dữ liệu chưa được xác minh."
    )


def test_countable_contribution_gets_stats_message(
    client: TestClient, reader: FakeReportReader, store: FakeContributionStore
) -> None:
    body = {"consent": True, "region_code": "29", "stats_consent": True, "reporter_token": TOKEN}
    response, _ = _post(client, reader, body)
    assert response.status_code == 200
    assert response.json() == {"status": "received", "message": RECEIVED_STATS_MESSAGE}
    record = store.records[0]
    assert record.reporter_hash == hash_reporter_token(TOKEN, PEPPER)
    assert record.campaign_id == CAMPAIGN_A
    assert record.is_sample is False


@pytest.mark.parametrize(
    "body",
    [
        {"consent": True, "region_code": "29"},
        {"consent": True, "region_code": "29", "stats_consent": False, "reporter_token": TOKEN},
        {"consent": True, "stats_consent": True, "reporter_token": TOKEN},
        {"consent": True, "region_code": "29", "stats_consent": True},
    ],
)
def test_non_countable_contribution_gets_default_message(
    client: TestClient, reader: FakeReportReader, body: dict[str, Any]
) -> None:
    response, _ = _post(client, reader, body)
    assert response.status_code == 200
    assert response.json() == {"status": "received", "message": RECEIVED_MESSAGE}


def test_stub_report_with_stats_consent_gets_default_message(
    client: TestClient, reader: FakeReportReader
) -> None:
    body = {"consent": True, "region_code": "29", "stats_consent": True, "reporter_token": TOKEN}
    stub = {"provider": "stub", "model_id": "stub", "mode": "stub", "is_stub": True}
    response, _ = _post(client, reader, body, model_info=stub)
    assert response.json()["message"] == RECEIVED_MESSAGE


def test_decline_with_stats_fields_writes_nothing(
    client: TestClient, reader: FakeReportReader, store: FakeContributionStore
) -> None:
    body = {"consent": False, "stats_consent": True, "reporter_token": TOKEN}
    response, _ = _post(client, reader, body)
    assert response.json() == {"status": "declined", "message": DECLINED_MESSAGE}
    assert store.records == []


def test_raw_token_never_in_response_or_logs(
    client: TestClient,
    reader: FakeReportReader,
    store: FakeContributionStore,
    caplog: pytest.LogCaptureFixture,
) -> None:
    body = {"consent": True, "region_code": "29", "stats_consent": True, "reporter_token": TOKEN}
    with caplog.at_level(logging.DEBUG):
        response, _ = _post(client, reader, body)
    assert response.status_code == 200
    assert TOKEN not in response.text
    assert TOKEN not in caplog.text
    assert TOKEN not in store.records[0].model_dump_json()


def test_invalid_token_is_422_and_not_echoed(
    client: TestClient, reader: FakeReportReader, store: FakeContributionStore
) -> None:
    bad = "token sai định dạng!!"
    body = {"consent": True, "stats_consent": True, "reporter_token": bad}
    response, _ = _post(client, reader, body)
    assert response.status_code == 422
    assert bad not in response.text
    assert store.records == []


def test_pepper_is_taken_from_settings(
    client: TestClient, reader: FakeReportReader, store: FakeContributionStore
) -> None:
    client.app.dependency_overrides[get_settings] = lambda: Settings(  # type: ignore[attr-defined]
        _env_file=None, REPORTER_HASH_PEPPER=None
    )
    body = {"consent": True, "region_code": "29", "stats_consent": True, "reporter_token": TOKEN}
    _post(client, reader, body)
    assert store.records[0].reporter_hash == hash_reporter_token(TOKEN, None)
