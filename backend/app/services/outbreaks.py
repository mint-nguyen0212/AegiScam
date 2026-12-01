"""Ghép bản ghi campaign công khai thành schema Ổ dịch (T-10).

Quy tắc áp dụng ở đây, không ở SQL:
- Ngưỡng k ≥ 5 (kiro.md §4 mục 10): dưới 5 người báo cáo khác nhau thì ẩn số đếm
  (`report_count=null`, `count_hidden=true`).
- Mọi campaign công khai có `is_sample` theo dữ liệu nguồn (kiro.md D9). Mục `period_note` nêu
  rõ đây là dữ liệu mẫu.
"""

from __future__ import annotations

from typing import Final

from app.ai.privacy.thresholds import MIN_REPORTERS
from app.repositories.campaigns import CampaignDetailRecord, PublicCampaign
from app.schemas.outbreaks import CampaignDetail, OutbreakListItem

MAX_RELATED_ENTITIES: Final = 10
SAMPLE_PERIOD_NOTE: Final = "Dữ liệu mẫu, không phải số liệu thật."


def _visible_count(report_count: int, distinct_reporters: int) -> tuple[int | None, bool]:
    """Trả (số đếm hiển thị, có bị ẩn không). Dưới ngưỡng thì số đếm là None."""
    hidden = distinct_reporters < MIN_REPORTERS
    return (None if hidden else report_count), hidden


def to_list_item(campaign: PublicCampaign) -> OutbreakListItem:
    count, hidden = _visible_count(campaign.report_count, campaign.distinct_reporters)
    return OutbreakListItem(
        id=campaign.id,
        title=campaign.title,
        scenario_family=campaign.scenario_family,
        status="approved",
        first_seen=campaign.first_seen,
        last_seen=campaign.last_seen,
        report_count=count,
        count_hidden=hidden,
        audience_groups=campaign.audience_groups,
        is_sample=campaign.is_sample,
    )


def to_campaign_detail(record: CampaignDetailRecord) -> CampaignDetail:
    campaign = record.campaign
    item = to_list_item(campaign)
    return CampaignDetail(
        **item.model_dump(),
        summary=campaign.summary,
        psychological_tactics=campaign.psychological_tactics,
        indicators=campaign.indicators,
        timeline=campaign.timeline,
        # Chưa có nguồn dữ liệu cho đoạn mẫu đã che và biến thể. Để rỗng, không bịa.
        sample_snippets_masked=[],
        related_entities=record.related_entities[:MAX_RELATED_ENTITIES],
        variants=[],
        period_note=SAMPLE_PERIOD_NOTE if campaign.is_sample else None,
    )
