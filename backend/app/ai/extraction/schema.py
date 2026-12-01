"""Schema đầu ra mà mô hình phải trả về cho một report (B-08). Nội bộ, không phải API công khai.

Pipeline ép mô hình trả đúng schema này qua `response_format` và validate lại bằng Pydantic.
Đầu ra sai schema (thừa trường, sai kiểu, sai khoảng) là `ProviderBadOutput`, router thử lại.
Chuỗi trong schema là dữ liệu thô: chưa che PII. Pipeline che trước khi lưu hoặc trả về.
"""

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.ai_enums import AudienceGroup, ScenarioFamily
from app.schemas.analysis import ExtractedEntity


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SpanOut(_Strict):
    """Đoạn văn bản bị coi là đáng ngờ, kèm lý do ngắn."""

    evidence_id: str | None = None
    text: str
    reason: str


class OcrText(_Strict):
    """Chữ đọc được từ một ảnh. `text` là None hoặc rỗng nếu ảnh không có chữ."""

    evidence_id: str
    text: str | None = None


class ExtractionOutput(_Strict):
    scenario_family: ScenarioFamily
    summary: str = Field(min_length=1)
    requested_actions: list[str] = Field(default_factory=list)
    psychological_tactics: list[str] = Field(default_factory=list)
    urgency: str | None = None
    target_audience: AudienceGroup | None = None
    suspicious_spans: list[SpanOut] = Field(default_factory=list)
    # Thực thể có `role`: `suspect` (kẻ lừa đảo dùng để nhận tiền hoặc dẫn người dùng) hoặc
    # `other` (thông tin của người nhận cảnh báo hoặc người khác). Xem kiro.md D2.
    entities: list[ExtractedEntity] = Field(default_factory=list)
    evidence_texts: list[OcrText] = Field(default_factory=list)
    confidence: float = Field(ge=0, le=1)
    explanation: str = Field(min_length=1)
    recommendations: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


__all__ = ["ExtractionOutput", "OcrText", "SpanOut"]
