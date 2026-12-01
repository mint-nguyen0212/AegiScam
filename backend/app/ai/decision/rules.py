"""Quy tắc quyết định trạng thái phân tích (B-08). Hàm thuần, không I/O.

Thứ tự kiểm tra (dừng ở điều kiện đầu tiên đúng):
1. Không có nội dung đọc được (không gọi mô hình) → insufficient_evidence.
2. Mô hình không trả đầu ra đúng schema sau khi thử lại → insufficient_evidence.
3. Mô hình trả `none_detected` → insufficient_evidence (D1).
4. Độ tin cậy dưới MIN_CONFIDENCE → insufficient_evidence.
5. Số chỉ báo dưới MIN_INDICATORS → insufficient_evidence.
6. Còn lại → novel_candidate. Đây là ứng viên, không phải campaign đã xác nhận.

Matching với campaign đã duyệt (B-09) chưa có, nên B-08 không bao giờ trả known_campaign*.
"""

from dataclasses import dataclass

from app.ai.decision.config import (
    EXTRACTION_FAILED_REASON,
    FEW_INDICATORS_REASON,
    HIGH_RISK_INDICATORS,
    LOW_CONFIDENCE_REASON,
    MIN_CONFIDENCE,
    MIN_INDICATORS,
    NO_CONTENT_REASON,
    NONE_DETECTED_REASON,
    NOVEL_REASON,
)
from app.ai.extraction.schema import ExtractionOutput
from app.schemas.ai_enums import AnalysisStatus, RiskLevel, ScenarioFamily


@dataclass(frozen=True)
class Indicators:
    requested_action: bool
    psychological_tactic: bool
    suspect_entity: bool
    suspicious_span: bool

    @property
    def count(self) -> int:
        return sum(
            (
                self.requested_action,
                self.psychological_tactic,
                self.suspect_entity,
                self.suspicious_span,
            )
        )


@dataclass(frozen=True)
class Decision:
    status: AnalysisStatus
    risk: RiskLevel
    scenario: ScenarioFamily
    reason: str


def count_indicators(output: ExtractionOutput, *, valid_suspects: int) -> Indicators:
    """Đếm bốn chỉ báo. `valid_suspects` là số thực thể `suspect` hợp lệ sau khi chuẩn hóa."""
    return Indicators(
        requested_action=any(item.strip() for item in output.requested_actions),
        psychological_tactic=any(item.strip() for item in output.psychological_tactics),
        suspect_entity=valid_suspects > 0,
        suspicious_span=any(span.text.strip() for span in output.suspicious_spans),
    )


def _insufficient(reason: str) -> Decision:
    # Mọi kết quả insufficient đều dùng `none_detected` và `low`: hệ thống không khẳng định
    # kịch bản nào khi chưa đủ bằng chứng.
    return Decision(
        status=AnalysisStatus.INSUFFICIENT_EVIDENCE,
        risk=RiskLevel.LOW,
        scenario=ScenarioFamily.NONE_DETECTED,
        reason=reason,
    )


def decide(
    *,
    output: ExtractionOutput | None,
    indicators: Indicators | None,
    skipped: bool,
) -> Decision:
    """Quyết định trạng thái. `output` và `indicators` là None khi không có kết quả mô hình."""
    if skipped:
        return _insufficient(NO_CONTENT_REASON)
    if output is None or indicators is None:
        return _insufficient(EXTRACTION_FAILED_REASON)
    if output.scenario_family == ScenarioFamily.NONE_DETECTED:
        return _insufficient(NONE_DETECTED_REASON)
    if output.confidence < MIN_CONFIDENCE:
        return _insufficient(LOW_CONFIDENCE_REASON)
    if indicators.count < MIN_INDICATORS:
        return _insufficient(
            FEW_INDICATORS_REASON.format(count=indicators.count, minimum=MIN_INDICATORS)
        )
    risk = RiskLevel.HIGH if indicators.count >= HIGH_RISK_INDICATORS else RiskLevel.MEDIUM
    return Decision(
        status=AnalysisStatus.NOVEL_CANDIDATE,
        risk=risk,
        scenario=output.scenario_family,
        reason=NOVEL_REASON,
    )
