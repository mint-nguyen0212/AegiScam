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
    """Yêu cầu đóng góp.

    `stats_consent` là lựa chọn riêng: cho phép dùng bản ghi vào thống kê tổng hợp công khai
    (k ≥ 5).
    `reporter_token` là UUID ngẫu nhiên do trình duyệt tạo khi người dùng đồng ý; server chỉ lưu
    băm của nó (D12), dùng để đếm số người báo cáo khác nhau.
    """

    consent: bool
    region_code: str | None = None
    audience_group: AudienceGroup | None = None
    stats_consent: bool = False
    reporter_token: str | None = Field(
        default=None, min_length=16, max_length=64, pattern=r"^[A-Za-z0-9_-]+$"
    )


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
    campaign_id: str | None = None
    reporter_hash: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    stats_consent: bool = False
    is_sample: bool = False


Period = Literal["7d", "30d", "90d", "all"]


class AggregateKey(_Strict):
    """Khóa gom nhóm để đếm người báo cáo khác nhau (ngưỡng k ≥ 5, kiro.md §4 mục 10)."""

    period: Period
    campaign_id: str | None = None
    scenario_family: ScenarioFamily | None = None
    region_code: str | None = None
    audience_group: AudienceGroup | None = None
