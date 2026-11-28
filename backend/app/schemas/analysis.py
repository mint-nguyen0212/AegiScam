"""Schema phân tích báo cáo lừa đảo (Bro sở hữu).

`EvidenceInput` và `ReportInput` là kiểu nội bộ giữa API và pipeline, không phải API công khai.
Các kiểu còn lại là phần của `AnalysisResult` trả về cho frontend.
Mọi chuỗi hiển thị cho người dùng viết bằng tiếng Việt (kiro.md D10).
"""

from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.ai_enums import (
    AnalysisStatus,
    AudienceGroup,
    BlocklistStatus,
    EntityType,
    EvidenceKind,
    RiskLevel,
    ScenarioFamily,
)


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class EvidenceInput(_Strict):
    """Một bằng chứng của report: một đoạn text hoặc một ảnh. Dữ liệu ảnh không vào JSON."""

    evidence_id: str
    kind: EvidenceKind
    order: int = Field(ge=0)
    text: str | None = None
    data: bytes | None = Field(default=None, exclude=True, repr=False)
    mime: str | None = None


class ReportInput(_Strict):
    """Đầu vào của pipeline cho một lần gửi (một report, có thể nhiều evidence)."""

    report_id: str
    text: str | None = None
    evidences: list[EvidenceInput] = Field(default_factory=list)


class ExtractedEntity(_Strict):
    """Thực thể do LLM trích ra. Chỉ `role="suspect"` mới đi vào Blocklist workflow (kiro.md D2)."""

    type: EntityType
    value: str
    role: Literal["suspect", "other"]
    evidence_id: str | None = None


class ResolvedEntity(_Strict):
    """Thực thể sau chuẩn hóa và tra Blocklist. Không gọi LLM, không gọi mạng."""

    type: EntityType
    normalized_value: str
    valid: bool
    role: Literal["suspect", "other"]
    blocklist_status: BlocklistStatus
    campaign_ids: list[str] = Field(default_factory=list)


class SuspiciousSpan(_Strict):
    """Đoạn văn bản bị coi là đáng ngờ, đã che PII của nạn nhân."""

    evidence_id: str | None = None
    text: str
    reason: str


class EvidenceSummary(_Strict):
    evidence_id: str
    extracted_text_masked: str | None
    quality: Literal["good", "low", "unreadable"]


class CampaignMatch(_Strict):
    campaign_id: str
    title: str
    similarity: float | None = Field(default=None, ge=0, le=1)
    match_basis: list[str] = Field(default_factory=list)
    # Điểm giống và khác so với campaign khớp, là câu mô tả ngắn (không phải số điểm).
    shared_points: list[str] = Field(default_factory=list)
    different_points: list[str] = Field(default_factory=list)


class ModelInfo(_Strict):
    """Thông tin model đã tạo kết quả. Kết quả stub phải được gắn nhãn (kiro.md §4 mục 13)."""

    provider: str
    model_id: str
    mode: Literal["stub", "real"]
    is_stub: bool

    @model_validator(mode="after")
    def _stub_flag_matches_mode(self) -> Self:
        if self.is_stub != (self.mode == "stub"):
            raise ValueError("is_stub phải khớp với mode (stub khi mode='stub')")
        return self


class AnalysisResult(_Strict):
    """Kết quả phân tích một report.

    Bất biến theo kiro.md D1: nội dung không có dấu hiệu lừa đảo được trả
    `insufficient_evidence`, `risk_level="low"`, `scenario_family="none_detected"`.
    Trạng thái known_campaign* phải có ít nhất một campaign khớp.
    """

    report_id: str
    analysis_status: AnalysisStatus
    risk_level: RiskLevel
    scenario_family: ScenarioFamily
    summary: str
    requested_actions: list[str] = Field(default_factory=list)
    psychological_tactics: list[str] = Field(default_factory=list)
    urgency: str | None = None
    target_audience: AudienceGroup | None = None
    suspicious_spans: list[SuspiciousSpan] = Field(default_factory=list)
    entities: list[ResolvedEntity] = Field(default_factory=list)
    matched_campaigns: list[CampaignMatch] = Field(default_factory=list)
    explanation: str
    recommendations: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    flags: list[str] = Field(default_factory=list)
    confidence: float = Field(ge=0, le=1)
    evidence_summaries: list[EvidenceSummary] = Field(default_factory=list)
    model_info: ModelInfo

    @model_validator(mode="after")
    def _check_status_invariants(self) -> Self:
        if self.scenario_family == ScenarioFamily.NONE_DETECTED and (
            self.analysis_status != AnalysisStatus.INSUFFICIENT_EVIDENCE
            or self.risk_level != RiskLevel.LOW
        ):
            raise ValueError(
                "scenario_family=none_detected yêu cầu analysis_status=insufficient_evidence "
                "và risk_level=low (kiro.md D1)"
            )
        known = {AnalysisStatus.KNOWN_CAMPAIGN, AnalysisStatus.KNOWN_CAMPAIGN_VARIANT}
        if self.analysis_status in known and not self.matched_campaigns:
            raise ValueError("known_campaign* yêu cầu ít nhất một matched_campaigns")
        return self
