"""Schema khu vực Ổ dịch (Teammate sở hữu, kiro.md §4 mục 6, 10 và D9).

Quy tắc:
- Chỉ campaign `approved` được công khai (status luôn là "approved").
- Số liệu theo khu vực hoặc campaign chỉ hiện khi có ít nhất 5 người báo cáo khác nhau (k ≥ 5).
  Dưới ngưỡng: `count_hidden=true` và số đếm là `null`.
"""

from datetime import date, datetime
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.ai_enums import AudienceGroup, EntityType, ScenarioFamily
from app.schemas.common import Page, Period


def _check_hidden(count: object | None, hidden: bool, where: str) -> None:
    if hidden and count is not None:
        raise ValueError(f"{where}: khi ẩn số liệu thì count phải là null")
    if not hidden and count is None:
        raise ValueError(f"{where}: khi hiện số liệu thì count không được null")


class OutbreakListItem(BaseModel):
    """Một campaign trong danh sách Ổ dịch."""

    model_config = ConfigDict(extra="forbid")

    id: str
    title: str
    scenario_family: ScenarioFamily
    status: Literal["approved"]
    first_seen: datetime
    last_seen: datetime
    report_count: int | None = Field(default=None, ge=0)
    count_hidden: bool
    audience_groups: list[AudienceGroup] = Field(default_factory=list)
    is_sample: bool

    @model_validator(mode="after")
    def _count_visibility(self) -> Self:
        _check_hidden(self.report_count, self.count_hidden, "report_count")
        return self


class TimelineEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    date: date
    event: str


class RelatedEntity(BaseModel):
    """Thực thể liên quan đã chuẩn hóa (không kèm giá trị thô)."""

    model_config = ConfigDict(extra="forbid")

    type: EntityType
    normalized_value: str


class CampaignDetail(OutbreakListItem):
    """Chi tiết campaign công khai. Mọi nội dung mẫu đã che PII."""

    summary: str
    psychological_tactics: list[str] = Field(default_factory=list)
    indicators: list[str] = Field(default_factory=list)
    timeline: list[TimelineEvent] = Field(default_factory=list)
    sample_snippets_masked: list[str] = Field(default_factory=list)
    related_entities: list[RelatedEntity] = Field(default_factory=list, max_length=10)
    variants: list[str] = Field(default_factory=list)
    period_note: str | None = None


class MapRegion(BaseModel):
    """Một tỉnh/thành trên bản đồ của MỘT chiến dịch.

    `reporter_count` là số người báo cáo khác nhau (ước tính theo thiết bị).
    """

    model_config = ConfigDict(extra="forbid")

    code: str
    name: str
    reporter_count: int | None = Field(default=None, ge=0)
    count_hidden: bool

    @model_validator(mode="after")
    def _count_visibility(self) -> Self:
        _check_hidden(
            self.reporter_count, self.count_hidden, f"regions[{self.code}].reporter_count"
        )
        return self


class MapResponse(BaseModel):
    """Phản hồi của GET /api/outbreaks/map?campaign_id=&period= (P1). Luôn trả đủ 34 tỉnh/thành."""

    model_config = ConfigDict(extra="forbid")

    campaign_id: str
    campaign_title: str
    period: Period
    regions: list[MapRegion]
    is_sample: bool
    note: str


class RegionStats(BaseModel):
    """Phản hồi của GET /api/outbreaks/regions/{code}?campaign_id=&period= (P1).

    Khi `count_hidden=true` thì `reporter_count`, `report_total`, `last_reported_on` đều là null.
    """

    model_config = ConfigDict(extra="forbid")

    code: str
    name: str
    campaign_id: str
    period: Period
    reporter_count: int | None = Field(default=None, ge=0)
    report_total: int | None = Field(default=None, ge=0)
    last_reported_on: date | None = None
    count_hidden: bool
    is_sample: bool
    note: str

    @model_validator(mode="after")
    def _count_visibility(self) -> Self:
        _check_hidden(self.reporter_count, self.count_hidden, "reporter_count")
        _check_hidden(self.report_total, self.count_hidden, "report_total")
        _check_hidden(self.last_reported_on, self.count_hidden, "last_reported_on")
        return self


class RegionCampaigns(Page[OutbreakListItem]):
    """Phản hồi của GET /api/outbreaks/regions/{code}/campaigns (P1)."""

    code: str
