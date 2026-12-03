"""GET /api/outbreaks/map và /regions/{code}: đủ 34 tỉnh/thành, ngưỡng k ≥ 5, nguồn sample/live.

Dùng repository giả qua app.dependency_overrides. Không kết nối Postgres thật.
"""

from __future__ import annotations

import json
from datetime import UTC, date, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.deps import get_campaign_repository, get_outbreak_stats_repository, get_settings
from app.main import create_app
from app.repositories.campaigns import CampaignDetailRecord, PublicCampaign
from app.repositories.outbreak_stats import RegionAggregate
from app.schemas.ai_enums import AudienceGroup, ScenarioFamily
from app.schemas.errors import ErrorResponse
from app.schemas.outbreaks import MapResponse, RegionStats, TimelineEvent

CAMPAIGN_ID = "cv-don-hang-nhanh"
LAST_UTC = datetime(2026, 11, 30, 18, 30, tzinfo=UTC)  # 01/12 theo giờ Việt Nam


def _campaign(campaign_id: str) -> PublicCampaign:
    return PublicCampaign(
        id=campaign_id,
        title=f"{campaign_id} (dữ liệu mẫu)",
        scenario_family=ScenarioFamily.FAKE_RECRUITMENT,
        summary="Tóm tắt mẫu.",
        first_seen=datetime(2026, 9, 3, tzinfo=UTC),
        last_seen=datetime(2026, 10, 15, tzinfo=UTC),
        report_count=18,
        distinct_reporters=11,
        audience_groups=[AudienceGroup.JOBSEEKER],
        psychological_tactics=[],
        indicators=[],
        timeline=[TimelineEvent(date=date(2026, 9, 3), event="Bắt đầu")],
        requested_actions=[],
        is_sample=True,
    )


class FakeCampaignRepo:
    def __init__(self) -> None:
        record = CampaignDetailRecord(campaign=_campaign(CAMPAIGN_ID), related_entities=[])
        self._details = {CAMPAIGN_ID: record}
        self.detail_calls: list[tuple[str, int]] = []

    async def get_public_detail(
        self, campaign_id: str, *, entity_limit: int = 10
    ) -> CampaignDetailRecord | None:
        self.detail_calls.append((campaign_id, entity_limit))
        return self._details.get(campaign_id)


class FakeStatsRepo:
    """Trả số liệu thật đã cài sẵn và ghi lại tham số API truyền xuống."""

    def __init__(self, aggregates: list[RegionAggregate]) -> None:
        self._aggregates = aggregates
        self.calls: list[dict[str, Any]] = []

    async def region_aggregates(
        self,
        *,
        campaign_id: str,
        period: str,
        is_sample: bool,
        region_code: str | None = None,
    ) -> list[RegionAggregate]:
        self.calls.append(
            {
                "campaign_id": campaign_id,
                "period": period,
                "is_sample": is_sample,
                "region_code": region_code,
            }
        )
        return [
            agg for agg in self._aggregates if region_code is None or agg.region_code == region_code
        ]


AGGREGATES = [
    RegionAggregate("29", 12, 31, LAST_UTC),  # TP. Hồ Chí Minh: hiện
    RegionAggregate("01", 5, 5, LAST_UTC),  # đúng ngưỡng: hiện
    RegionAggregate("03", 4, 4, LAST_UTC),  # sát ngưỡng: ẩn
    RegionAggregate("02", 3, 17, LAST_UTC),  # số lạ: 3 người, 17 lượt: ẩn
]


def _client(
    *,
    source: str = "sample",
    aggregates: list[RegionAggregate] | None = None,
) -> tuple[TestClient, FakeStatsRepo, FakeCampaignRepo]:
    stats = FakeStatsRepo(AGGREGATES if aggregates is None else aggregates)
    campaigns = FakeCampaignRepo()
    app = create_app()
    app.dependency_overrides[get_campaign_repository] = lambda: campaigns
    app.dependency_overrides[get_outbreak_stats_repository] = lambda: stats
    app.dependency_overrides[get_settings] = lambda: Settings(
        _env_file=None, OUTBREAK_STATS_SOURCE=source
    )
    return TestClient(app), stats, campaigns


@pytest.fixture
def client() -> TestClient:
    return _client()[0]


# --- /map ---


def test_map_returns_all_34_regions_in_file_order(client: TestClient) -> None:
    body = client.get("/api/outbreaks/map", params={"campaign_id": CAMPAIGN_ID}).json()
    MapResponse.model_validate(body)
    codes = [region["code"] for region in body["regions"]]
    assert codes == [f"{n:02d}" for n in range(1, 35)]
    names = {region["code"]: region["name"] for region in body["regions"]}
    assert names["29"] == "TP. Hồ Chí Minh"
    assert body["campaign_id"] == CAMPAIGN_ID
    assert body["campaign_title"] == f"{CAMPAIGN_ID} (dữ liệu mẫu)"
    assert body["period"] == "30d"


def test_map_hides_below_threshold_and_shows_at_threshold(client: TestClient) -> None:
    body = client.get("/api/outbreaks/map", params={"campaign_id": CAMPAIGN_ID}).json()
    regions = {region["code"]: region for region in body["regions"]}
    assert regions["29"] == {
        "code": "29",
        "name": "TP. Hồ Chí Minh",
        "reporter_count": 12,
        "count_hidden": False,
    }
    assert regions["01"]["reporter_count"] == 5
    assert regions["01"]["count_hidden"] is False
    assert regions["03"]["reporter_count"] is None  # 4 người
    assert regions["03"]["count_hidden"] is True
    assert regions["02"]["reporter_count"] is None  # 3 người
    assert regions["02"]["count_hidden"] is True


def test_map_hidden_region_real_numbers_never_appear_in_response() -> None:
    client, _, _ = _client(aggregates=[RegionAggregate("02", 3, 17, LAST_UTC)])
    response = client.get("/api/outbreaks/map", params={"campaign_id": CAMPAIGN_ID})
    body = response.json()
    entry = next(region for region in body["regions"] if region["code"] == "02")
    assert set(entry) == {"code", "name", "reporter_count", "count_hidden"}
    assert entry["reporter_count"] is None
    assert "17" not in json.dumps(entry)
    assert all(region["reporter_count"] is None for region in body["regions"])
    # Mã tỉnh "17" là mã hợp lệ nên không kiểm cả chuỗi phản hồi; số thật không có trong note.
    assert "17" not in body["note"]
    # `x-request-id` (UUID ngẫu nhiên) và `date` (giờ hiện tại) có thể tình cờ chứa "17", nên loại
    # khỏi phép kiểm; các header còn lại phải không chứa số thật.
    volatile = {"x-request-id", "date"}
    assert all(
        "17" not in value for name, value in response.headers.items() if name not in volatile
    )


def test_map_region_without_data_is_hidden(client: TestClient) -> None:
    body = client.get("/api/outbreaks/map", params={"campaign_id": CAMPAIGN_ID}).json()
    entry = next(region for region in body["regions"] if region["code"] == "34")
    assert entry["count_hidden"] is True
    assert entry["reporter_count"] is None


def test_map_with_no_data_at_all_hides_every_region() -> None:
    client, _, _ = _client(aggregates=[])
    body = client.get("/api/outbreaks/map", params={"campaign_id": CAMPAIGN_ID}).json()
    assert len(body["regions"]) == 34
    assert all(region["count_hidden"] for region in body["regions"])


def test_map_ignores_unknown_region_codes_from_repository() -> None:
    client, _, _ = _client(aggregates=[RegionAggregate("99", 50, 80, LAST_UTC)])
    body = client.get("/api/outbreaks/map", params={"campaign_id": CAMPAIGN_ID}).json()
    assert len(body["regions"]) == 34
    assert all(region["count_hidden"] for region in body["regions"])


def test_map_default_period_is_30d_and_period_is_forwarded() -> None:
    client, stats, _ = _client()
    client.get("/api/outbreaks/map", params={"campaign_id": CAMPAIGN_ID})
    client.get("/api/outbreaks/map", params={"campaign_id": CAMPAIGN_ID, "period": "7d"})
    assert [call["period"] for call in stats.calls] == ["30d", "7d"]
    assert all(call["region_code"] is None for call in stats.calls)


def test_map_note_is_vietnamese_and_marks_sample_data() -> None:
    sample = _client(source="sample")[0]
    live = _client(source="live")[0]
    sample_note = sample.get("/api/outbreaks/map", params={"campaign_id": CAMPAIGN_ID}).json()[
        "note"
    ]
    live_note = live.get("/api/outbreaks/map", params={"campaign_id": CAMPAIGN_ID}).json()["note"]
    assert "người báo cáo khác nhau" in sample_note
    assert "ước tính theo thiết bị" in sample_note
    assert "ít nhất 5" in sample_note
    assert "hệ thống ghi nhận lượt báo cáo" in sample_note
    assert sample_note.endswith("Dữ liệu mẫu.")
    assert "Dữ liệu mẫu" not in live_note


def test_map_source_sample_passes_is_sample_true_to_repository() -> None:
    client, stats, _ = _client(source="sample")
    body = client.get("/api/outbreaks/map", params={"campaign_id": CAMPAIGN_ID}).json()
    assert stats.calls[-1]["is_sample"] is True
    assert body["is_sample"] is True


def test_map_source_live_passes_is_sample_false_to_repository() -> None:
    client, stats, _ = _client(source="live")
    body = client.get("/api/outbreaks/map", params={"campaign_id": CAMPAIGN_ID}).json()
    assert stats.calls[-1]["is_sample"] is False
    assert body["is_sample"] is False


def test_map_default_source_is_sample() -> None:
    assert Settings(_env_file=None).OUTBREAK_STATS_SOURCE == "sample"


def test_map_unknown_campaign_returns_404_d11() -> None:
    client, stats, _ = _client()
    response = client.get("/api/outbreaks/map", params={"campaign_id": "khong-co"})
    assert response.status_code == 404
    body = response.json()
    ErrorResponse.model_validate(body)
    assert body["error"]["code"] == "not_found"
    assert body["error"]["message"] == "Không tìm thấy chiến dịch."
    assert stats.calls == []  # không đọc thống kê của campaign không công khai


def test_map_requires_campaign_id(client: TestClient) -> None:
    response = client.get("/api/outbreaks/map")
    assert response.status_code == 422
    ErrorResponse.model_validate(response.json())


def test_map_rejects_unknown_period(client: TestClient) -> None:
    response = client.get("/api/outbreaks/map", params={"campaign_id": CAMPAIGN_ID, "period": "1y"})
    assert response.status_code == 422


def test_map_checks_campaign_without_loading_entities() -> None:
    client, _, campaigns = _client()
    client.get("/api/outbreaks/map", params={"campaign_id": CAMPAIGN_ID})
    assert campaigns.detail_calls == [(CAMPAIGN_ID, 0)]


# --- /regions/{code} ---


def test_region_visible_returns_counts_and_vietnam_local_date(client: TestClient) -> None:
    response = client.get("/api/outbreaks/regions/29", params={"campaign_id": CAMPAIGN_ID})
    assert response.status_code == 200
    body = response.json()
    stats = RegionStats.model_validate(body)
    assert stats.name == "TP. Hồ Chí Minh"
    assert stats.reporter_count == 12
    assert stats.report_total == 31
    assert body["last_reported_on"] == "2026-12-01"  # 2026-11-30T18:30Z là 01/12 giờ Việt Nam
    assert stats.count_hidden is False
    assert stats.is_sample is True
    assert body["period"] == "30d"
    assert body["campaign_id"] == CAMPAIGN_ID
    assert "Dữ liệu mẫu" in body["note"]


def test_region_exactly_five_reporters_is_visible(client: TestClient) -> None:
    body = client.get("/api/outbreaks/regions/01", params={"campaign_id": CAMPAIGN_ID}).json()
    assert body["count_hidden"] is False
    assert body["reporter_count"] == 5


def test_region_hidden_returns_all_nulls_and_leaks_no_real_number() -> None:
    client, _, _ = _client()
    response = client.get("/api/outbreaks/regions/02", params={"campaign_id": CAMPAIGN_ID})
    assert response.status_code == 200
    body = response.json()
    assert body["count_hidden"] is True
    assert body["reporter_count"] is None
    assert body["report_total"] is None
    assert body["last_reported_on"] is None
    assert body["note"].startswith("Chưa đủ dữ liệu để công bố số lượng.")
    # Mã tỉnh "17" là mã hợp lệ nên không kiểm cả chuỗi phản hồi; số thật không có trong note.
    assert "17" not in body["note"]
    assert "2026-11-30" not in response.text
    assert "2026-12-01" not in response.text


def test_region_at_four_reporters_is_hidden(client: TestClient) -> None:
    body = client.get("/api/outbreaks/regions/03", params={"campaign_id": CAMPAIGN_ID}).json()
    assert body["count_hidden"] is True
    assert body["reporter_count"] is None


def test_region_without_data_is_hidden(client: TestClient) -> None:
    body = client.get("/api/outbreaks/regions/34", params={"campaign_id": CAMPAIGN_ID}).json()
    assert body["count_hidden"] is True
    assert body["report_total"] is None
    assert body["last_reported_on"] is None


def test_region_asks_repository_for_that_region_only() -> None:
    client, stats, _ = _client(source="live")
    client.get("/api/outbreaks/regions/29", params={"campaign_id": CAMPAIGN_ID, "period": "90d"})
    assert stats.calls == [
        {"campaign_id": CAMPAIGN_ID, "period": "90d", "is_sample": False, "region_code": "29"}
    ]


def test_region_is_sample_follows_source() -> None:
    live_body = (
        _client(source="live")[0]
        .get("/api/outbreaks/regions/29", params={"campaign_id": CAMPAIGN_ID})
        .json()
    )
    assert live_body["is_sample"] is False
    assert "Dữ liệu mẫu" not in live_body["note"]


def test_region_unknown_code_returns_404_before_touching_data() -> None:
    client, stats, campaigns = _client()
    response = client.get("/api/outbreaks/regions/99", params={"campaign_id": CAMPAIGN_ID})
    assert response.status_code == 404
    body = response.json()
    ErrorResponse.model_validate(body)
    assert body["error"]["code"] == "not_found"
    assert body["error"]["message"] == "Không tìm thấy tỉnh/thành."
    assert stats.calls == []
    assert campaigns.detail_calls == []


def test_region_unknown_campaign_returns_404() -> None:
    client, stats, _ = _client()
    response = client.get("/api/outbreaks/regions/29", params={"campaign_id": "khong-co"})
    assert response.status_code == 404
    assert response.json()["error"]["message"] == "Không tìm thấy chiến dịch."
    assert stats.calls == []


def test_region_requires_campaign_id_and_valid_period(client: TestClient) -> None:
    assert client.get("/api/outbreaks/regions/29").status_code == 422
    response = client.get(
        "/api/outbreaks/regions/29", params={"campaign_id": CAMPAIGN_ID, "period": "1y"}
    )
    assert response.status_code == 422


def test_region_campaigns_route_is_still_not_implemented(client: TestClient) -> None:
    response = client.get("/api/outbreaks/regions/29/campaigns")
    assert response.status_code == 501
    assert response.json()["error"]["code"] == "not_implemented"
