"""Schema đóng góp dữ liệu có consent (Bro sở hữu, `api/contribution.py`).

Đóng góp là tùy chọn. Việc từ chối không ảnh hưởng đến phân tích cá nhân (kiro.md §4 mục 3).
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.ai_enums import AudienceGroup, ContributionStatus, ScenarioFamily


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ContributeRequest(_Strict):
    consent: bool
    region_code: str | None = None
    audience_group: AudienceGroup | None = None


class ContributeResponse(_Strict):
    status: ContributionStatus
    message: str


class ContributionRecord(_Strict):
    """Bản ghi nội bộ lưu vào store.

    `masked_summary` đã che PII của nạn nhân. `suspect_entities_normalized` là thực thể của kẻ lừa
    đảo ở dạng chuẩn hóa, dùng để đếm và đối chiếu Blocklist.
    """

    report_id: str
    consent: bool
    region_code: str | None = None
    audience_group: AudienceGroup | None = None
    masked_summary: str
    scenario_family: ScenarioFamily
    suspect_entities_normalized: list[str] = Field(default_factory=list)
    created_at: datetime


Period = Literal["7d", "30d", "90d", "all"]


class AggregateKey(_Strict):
    """Khóa gom nhóm để đếm người báo cáo khác nhau (ngưỡng k ≥ 5, kiro.md §4 mục 10)."""

    period: Period
    scenario_family: ScenarioFamily | None = None
    region_code: str | None = None
    audience_group: AudienceGroup | None = None
