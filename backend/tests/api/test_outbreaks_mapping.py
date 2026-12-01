"""Ghép bản ghi campaign thành schema Ổ dịch: ngưỡng k ≥ 5, is_sample, timeline, giới hạn entity."""

from __future__ import annotations

from datetime import UTC, date, datetime

from app.repositories.campaigns import CampaignDetailRecord, PublicCampaign
from app.schemas.ai_enums import AudienceGroup, EntityType, ScenarioFamily
from app.schemas.outbreaks import RelatedEntity, TimelineEvent
from app.services.outbreaks import MAX_RELATED_ENTITIES, to_campaign_detail, to_list_item

FIRST = datetime(2026, 9, 3, tzinfo=UTC)
LAST = datetime(2026, 10, 15, tzinfo=UTC)


def _campaign(*, report_count: int = 18, distinct_reporters: int = 11) -> PublicCampaign:
    return PublicCampaign(
        id="cv-don-hang-nhanh",
        title="Lừa cộng tác viên đẩy đơn hàng (dữ liệu mẫu)",
        scenario_family=ScenarioFamily.FAKE_RECRUITMENT,
        summary="Tóm tắt mẫu.",
        first_seen=FIRST,
        last_seen=LAST,
        report_count=report_count,
        distinct_reporters=distinct_reporters,
        audience_groups=[AudienceGroup.JOBSEEKER],
        psychological_tactics=["Hứa thu nhập cao"],
        indicators=["Yêu cầu nạp tiền"],
        timeline=[TimelineEvent(date=date(2026, 9, 3), event="Bắt đầu")],
        requested_actions=["Nạp tiền đặt cọc"],
        is_sample=True,
    )


def _entities(count: int) -> list[RelatedEntity]:
    return [
        RelatedEntity(type=EntityType.DOMAIN, normalized_value=f"mau-{i}.example")
        for i in range(count)
    ]


def test_list_item_shows_count_at_exactly_five_reporters() -> None:
    item = to_list_item(_campaign(report_count=18, distinct_reporters=5))
    assert item.report_count == 18
    assert item.count_hidden is False


def test_list_item_hides_count_below_five_reporters() -> None:
    item = to_list_item(_campaign(report_count=18, distinct_reporters=4))
    assert item.report_count is None
    assert item.count_hidden is True


def test_list_item_hides_count_when_reporters_are_zero() -> None:
    item = to_list_item(_campaign(report_count=0, distinct_reporters=0))
    assert item.report_count is None
    assert item.count_hidden is True


def test_list_item_keeps_status_approved_and_sample_flag() -> None:
    item = to_list_item(_campaign())
    assert item.status == "approved"
    assert item.is_sample is True
    assert item.audience_groups == [AudienceGroup.JOBSEEKER]


def test_detail_maps_timeline_and_marks_sample_period_note() -> None:
    record = CampaignDetailRecord(campaign=_campaign(), related_entities=[])
    detail = to_campaign_detail(record)
    assert detail.timeline == [TimelineEvent(date=date(2026, 9, 3), event="Bắt đầu")]
    assert detail.period_note is not None
    assert "Dữ liệu mẫu" in detail.period_note
    assert detail.sample_snippets_masked == []
    assert detail.variants == []


def test_detail_hides_count_for_small_campaign() -> None:
    record = CampaignDetailRecord(
        campaign=_campaign(report_count=20, distinct_reporters=3), related_entities=[]
    )
    detail = to_campaign_detail(record)
    assert detail.report_count is None
    assert detail.count_hidden is True


def test_detail_caps_related_entities_at_ten() -> None:
    assert MAX_RELATED_ENTITIES == 10
    record = CampaignDetailRecord(campaign=_campaign(), related_entities=_entities(12))
    detail = to_campaign_detail(record)
    assert len(detail.related_entities) == 10
    assert detail.related_entities[0].normalized_value == "mau-0.example"
