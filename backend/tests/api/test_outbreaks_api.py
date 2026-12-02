"""GET /api/outbreaks và GET /api/outbreaks/campaigns/{id}: chỉ approved, k ≥ 5, is_sample, lỗi D11.

Dùng repository giả qua app.dependency_overrides. Không kết nối Postgres thật.
"""

from __future__ import annotations

from datetime import UTC, date, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.deps import get_campaign_repository, get_settings
from app.main import create_app
from app.repositories.campaigns import CampaignDetailRecord, CampaignPage, PublicCampaign
from app.schemas.ai_enums import AudienceGroup, EntityType, ScenarioFamily
from app.schemas.errors import ErrorResponse
from app.schemas.outbreaks import CampaignDetail, OutbreakListItem, RelatedEntity, TimelineEvent

FIRST = datetime(2026, 9, 3, tzinfo=UTC)
LAST = datetime(2026, 10, 15, tzinfo=UTC)


def _campaign(
    campaign_id: str = "cv-don-hang-nhanh",
    *,
    scenario: ScenarioFamily = ScenarioFamily.FAKE_RECRUITMENT,
    report_count: int = 18,
    distinct_reporters: int = 11,
) -> PublicCampaign:
    return PublicCampaign(
        id=campaign_id,
        title=f"{campaign_id} (dữ liệu mẫu)",
        scenario_family=scenario,
        summary="Tóm tắt mẫu.",
        first_seen=FIRST,
        last_seen=LAST,
        report_count=report_count,
        distinct_reporters=distinct_reporters,
        audience_groups=[AudienceGroup.JOBSEEKER, AudienceGroup.STUDENT],
        psychological_tactics=["Hứa thu nhập cao"],
        indicators=["Yêu cầu nạp tiền trước khi nhận việc"],
        timeline=[TimelineEvent(date=date(2026, 9, 3), event="Bắt đầu")],
        requested_actions=["Nạp tiền đặt cọc"],
        is_sample=True,
    )


class FakeCampaignRepo:
    """Bản giả của repository công khai. Ghi lại tham số API truyền xuống."""

    def __init__(self, details: list[CampaignDetailRecord]) -> None:
        self._details = {d.campaign.id: d for d in details}
        self.list_calls: list[dict[str, Any]] = []
        self.detail_calls: list[tuple[str, int]] = []

    async def list_public(
        self,
        *,
        period: str,
        scenario: ScenarioFamily | None,
        group: AudienceGroup | None,
        page: int,
        page_size: int,
    ) -> CampaignPage:
        self.list_calls.append(
            {
                "period": period,
                "scenario": scenario,
                "group": group,
                "page": page,
                "page_size": page_size,
            }
        )
        items = [d.campaign for d in self._details.values()]
        if scenario is not None:
            items = [c for c in items if c.scenario_family is scenario]
        start = (page - 1) * page_size
        return CampaignPage(items=items[start : start + page_size], total=len(items))

    async def get_public_detail(
        self, campaign_id: str, *, entity_limit: int = 10
    ) -> CampaignDetailRecord | None:
        self.detail_calls.append((campaign_id, entity_limit))
        return self._details.get(campaign_id)


@pytest.fixture
def repo() -> FakeCampaignRepo:
    entities = [
        RelatedEntity(type=EntityType.BANK_ACCOUNT, normalized_value="9999123456780"),
        RelatedEntity(type=EntityType.DOMAIN, normalized_value="congtac-nhanh.example"),
    ]
    return FakeCampaignRepo(
        [
            CampaignDetailRecord(
                campaign=_campaign("cv-don-hang-nhanh"), related_entities=entities
            ),
            CampaignDetailRecord(
                campaign=_campaign(
                    "gia-mao-ngan-hang",
                    scenario=ScenarioFamily.BANK_OR_AUTHORITY_IMPERSONATION,
                    report_count=17,
                    distinct_reporters=3,
                ),
                related_entities=[],
            ),
        ]
    )


@pytest.fixture
def client(repo: FakeCampaignRepo) -> TestClient:
    app = create_app()
    app.dependency_overrides[get_campaign_repository] = lambda: repo
    return TestClient(app)


# --- Danh sách ---


def test_list_defaults_to_30d_period_and_first_page(
    client: TestClient, repo: FakeCampaignRepo
) -> None:
    response = client.get("/api/outbreaks")
    assert response.status_code == 200
    call = repo.list_calls[-1]
    assert call == {
        "period": "30d",
        "scenario": None,
        "group": None,
        "page": 1,
        "page_size": 20,
    }


def test_list_items_are_approved_sample_and_match_schema(client: TestClient) -> None:
    body = client.get("/api/outbreaks").json()
    assert body["total"] == 2
    for item in body["items"]:
        OutbreakListItem.model_validate(item)
        assert item["status"] == "approved"
        assert item["is_sample"] is True


def test_list_hides_report_count_when_fewer_than_five_reporters(client: TestClient) -> None:
    items = {item["id"]: item for item in client.get("/api/outbreaks").json()["items"]}
    assert items["gia-mao-ngan-hang"]["report_count"] is None
    assert items["gia-mao-ngan-hang"]["count_hidden"] is True
    assert items["cv-don-hang-nhanh"]["report_count"] == 18
    assert items["cv-don-hang-nhanh"]["count_hidden"] is False


def test_list_forwards_filters_and_pagination(client: TestClient, repo: FakeCampaignRepo) -> None:
    response = client.get(
        "/api/outbreaks",
        params={
            "period": "90d",
            "scenario": "fake_recruitment",
            "group": "student",
            "page": 2,
            "page_size": 1,
        },
    )
    assert response.status_code == 200
    call = repo.list_calls[-1]
    assert call["period"] == "90d"
    assert call["scenario"] is ScenarioFamily.FAKE_RECRUITMENT
    assert call["group"] is AudienceGroup.STUDENT
    assert call["page"] == 2
    assert call["page_size"] == 1


def test_list_rejects_unknown_scenario_with_d11_error(client: TestClient) -> None:
    response = client.get("/api/outbreaks", params={"scenario": "khong_co"})
    assert response.status_code == 422
    ErrorResponse.model_validate(response.json())
    assert response.json()["error"]["code"] == "validation_error"


def test_list_rejects_page_size_above_100(client: TestClient) -> None:
    response = client.get("/api/outbreaks", params={"page_size": 101})
    assert response.status_code == 422


def test_list_rejects_unknown_period(client: TestClient) -> None:
    response = client.get("/api/outbreaks", params={"period": "1y"})
    assert response.status_code == 422


def test_list_without_database_returns_503_d11() -> None:
    app = create_app()
    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None, DATABASE_URL=None)
    response = TestClient(app).get("/api/outbreaks")
    assert response.status_code == 503
    body = response.json()
    assert body["error"]["code"] == "service_not_configured"
    assert "items" not in body


# --- Chi tiết ---


def test_detail_returns_public_fields_with_sample_note(client: TestClient) -> None:
    response = client.get("/api/outbreaks/campaigns/cv-don-hang-nhanh")
    assert response.status_code == 200
    body = response.json()
    detail = CampaignDetail.model_validate(body)
    assert detail.id == "cv-don-hang-nhanh"
    assert detail.status == "approved"
    assert detail.is_sample is True
    assert body["timeline"] == [{"date": "2026-09-03", "event": "Bắt đầu"}]
    assert body["related_entities"] == [
        {"type": "bank_account", "normalized_value": "9999123456780"},
        {"type": "domain", "normalized_value": "congtac-nhanh.example"},
    ]
    assert body["variants"] == []
    assert body["sample_snippets_masked"] == []
    assert "Dữ liệu mẫu" in body["period_note"]


def test_detail_hides_count_below_five_reporters(client: TestClient) -> None:
    body = client.get("/api/outbreaks/campaigns/gia-mao-ngan-hang").json()
    assert body["report_count"] is None
    assert body["count_hidden"] is True


def test_detail_asks_repository_for_at_most_ten_entities(
    client: TestClient, repo: FakeCampaignRepo
) -> None:
    client.get("/api/outbreaks/campaigns/cv-don-hang-nhanh")
    assert repo.detail_calls[-1] == ("cv-don-hang-nhanh", 10)


def test_detail_unknown_or_not_public_returns_404_d11(client: TestClient) -> None:
    response = client.get("/api/outbreaks/campaigns/cv-ban-nhap")
    assert response.status_code == 404
    body = response.json()
    ErrorResponse.model_validate(body)
    assert body["error"]["code"] == "not_found"
    assert body["error"]["message"] == "Không tìm thấy chiến dịch."
    assert body["error"]["details"] is None


def test_detail_caps_entities_at_ten_even_if_repository_returns_more() -> None:
    entities = [
        RelatedEntity(type=EntityType.DOMAIN, normalized_value=f"mau-{i}.example")
        for i in range(12)
    ]
    repo = FakeCampaignRepo([CampaignDetailRecord(campaign=_campaign(), related_entities=entities)])
    app = create_app()
    app.dependency_overrides[get_campaign_repository] = lambda: repo
    body = TestClient(app).get("/api/outbreaks/campaigns/cv-don-hang-nhanh").json()
    assert len(body["related_entities"]) == 10


def test_detail_rejects_overlong_campaign_id(client: TestClient) -> None:
    response = client.get(f"/api/outbreaks/campaigns/{'a' * 101}")
    assert response.status_code == 422


def test_detail_without_database_returns_503_d11() -> None:
    app = create_app()
    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None, DATABASE_URL=None)
    response = TestClient(app).get("/api/outbreaks/campaigns/cv-don-hang-nhanh")
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "service_not_configured"
