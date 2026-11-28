"""Schema Blocklist (Teammate sở hữu, kiro.md §8, §4 mục 4 và D2).

Quy ước `type` và `entity_type` (chốt khi review T-02):
- `type` là giá trị của tham số truy vấn: `url`, `phone` hoặc `bank_account`.
- `entity_type` là loại thực thể đã chuẩn hóa. Tra `type=url` luôn cho `entity_type=domain`
  (T-06: URL và tên miền đều chuẩn hóa về host).
"""

from datetime import datetime
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.ai_enums import BlocklistStatus, EntityType

BlocklistLookupType = Literal["url", "phone", "bank_account"]

DISCLAIMER_PHRASE = "chưa có báo cáo không có nghĩa là an toàn"

_EXPECTED_ENTITY_TYPE: dict[str, set[EntityType]] = {
    "url": {EntityType.DOMAIN},
    "phone": {EntityType.PHONE},
    "bank_account": {EntityType.BANK_ACCOUNT},
}


class BlocklistLookupResponse(BaseModel):
    """Phản hồi của GET /api/blocklist/lookup."""

    model_config = ConfigDict(extra="forbid")

    type: BlocklistLookupType
    entity_type: EntityType
    normalized_value: str
    display_value: str
    status: BlocklistStatus
    report_count: int | None = Field(default=None, ge=0)
    first_reported_at: datetime | None = None
    last_reported_at: datetime | None = None
    related_campaign_ids: list[str] = Field(default_factory=list)
    is_sample: bool
    disclaimer: str
    recommendations: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _checks(self) -> Self:
        if self.entity_type not in _EXPECTED_ENTITY_TYPE[self.type]:
            raise ValueError(f"type={self.type} không đi với entity_type={self.entity_type}")
        if self.status == BlocklistStatus.NO_REPORT_FOUND:
            if DISCLAIMER_PHRASE not in self.disclaimer.lower():
                raise ValueError(
                    f"no_report_found bắt buộc disclaimer nêu rõ: '{DISCLAIMER_PHRASE}'"
                )
        return self
