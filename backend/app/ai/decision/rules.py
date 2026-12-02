"""Quy tắc quyết định trạng thái phân tích (B-08, B-09). Hàm thuần, không I/O.

Thứ tự kiểm tra, dừng ở điều kiện đầu tiên đúng:
1. Không có nội dung đọc được, hoặc mô hình không trả đầu ra hợp lệ → insufficient_evidence.
2. scenario_family = none_detected (D1) → insufficient_evidence, risk_level low.
3. Độ tin cậy dưới MIN_CONFIDENCE → insufficient_evidence.
4. Không có chỉ báo nào → insufficient_evidence.
5. Khi matching khả dụng và có đủ MIN_INDICATORS chỉ báo, xét ứng viên có điểm cao nhất:
   a. known_campaign: score ≥ known, và (trùng thực thể hoặc similarity ≥ strong).
   b. known_campaign_variant: variant ≤ score < known, và (cùng nhóm kịch bản hoặc trùng thủ
      thuật), và có ít nhất một điểm khác được nêu.
6. Còn lại: đủ MIN_INDICATORS chỉ báo → novel_candidate, ngược lại → insufficient_evidence.

Ứng viên chỉ đến từ campaign đã duyệt, nên không bao giờ gán known_* khi không có ứng viên.
Similarity không bao giờ là căn cứ duy nhất để kết luận kịch bản mới (novel cần chỉ báo).
"""

from dataclasses import dataclass

from app.ai.decision.config import (
    DEFAULT_THRESHOLDS,
    EXTRACTION_FAILED_REASON,
    FEW_INDICATORS_REASON,
    HIGH_RISK_INDICATORS,
    KNOWN_REASON,
    LOW_CONFIDENCE_REASON,
    MIN_CONFIDENCE,
    MIN_INDICATORS,
    NO_CONTENT_REASON,
    NO_INDICATOR_REASON,
    NONE_DETECTED_REASON,
    NOVEL_REASON,
    VARIANT_REASON,
    Thresholds,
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
class Candidate:
    """Một campaign đã duyệt được chấm điểm so với report.

    `similarity` là cosine đã kẹp về [0, 1], hoặc None khi không có vector (campaign chỉ được
    lấy theo thực thể). `basis`, `shared_points`, `different_points` là chuỗi tiếng Việt để
    hiển thị, không dùng để quyết định.
    """

    campaign_id: str
    title: str
    score: float
    similarity: float | None
    entity_overlap: bool
    scenario_match: bool
    shared_tactic: bool
    has_difference: bool
    basis: tuple[str, ...] = ()
    shared_points: tuple[str, ...] = ()
    different_points: tuple[str, ...] = ()


@dataclass(frozen=True)
class DecisionInput:
    """Mọi số liệu quyết định cần. Không chứa nội dung gốc, để calibrate ghi ra được."""

    skipped: bool
    extraction_ok: bool
    scenario: ScenarioFamily | None
    confidence: float
    indicators: Indicators | None
    reported_entity: bool
    matching_available: bool
    candidates: tuple[Candidate, ...] = ()


@dataclass(frozen=True)
class Decision:
    status: AnalysisStatus
    risk: RiskLevel
    scenario: ScenarioFamily
    reason: str
    matched: Candidate | None = None


def count_indicators(output: ExtractionOutput, *, valid_suspects: int) -> Indicators:
    """Đếm bốn chỉ báo. `valid_suspects` là số thực thể `suspect` hợp lệ sau khi chuẩn hóa."""
    return Indicators(
        requested_action=any(item.strip() for item in output.requested_actions),
        psychological_tactic=any(item.strip() for item in output.psychological_tactics),
        suspect_entity=valid_suspects > 0,
        suspicious_span=any(span.text.strip() for span in output.suspicious_spans),
    )


def _insufficient(reason: str) -> Decision:
    # Mọi kết quả insufficient dùng `none_detected` và `low`: hệ thống không khẳng định
    # kịch bản nào khi chưa đủ bằng chứng.
    return Decision(
        status=AnalysisStatus.INSUFFICIENT_EVIDENCE,
        risk=RiskLevel.LOW,
        scenario=ScenarioFamily.NONE_DETECTED,
        reason=reason,
    )


def _risk(count: int, reported_entity: bool) -> RiskLevel:
    if count >= HIGH_RISK_INDICATORS or reported_entity:
        return RiskLevel.HIGH
    return RiskLevel.MEDIUM


def _similarity(candidate: Candidate) -> float:
    return candidate.similarity or 0.0


def _best(candidates: tuple[Candidate, ...]) -> Candidate | None:
    if not candidates:
        return None
    return max(candidates, key=lambda c: (c.score, _similarity(c), c.campaign_id))


def decide(
    inp: DecisionInput,
    thresholds: Thresholds = DEFAULT_THRESHOLDS,
) -> Decision:
    """Quyết định trạng thái theo thứ tự trong docstring của module."""
    if inp.skipped:
        return _insufficient(NO_CONTENT_REASON)
    if not inp.extraction_ok or inp.indicators is None or inp.scenario is None:
        return _insufficient(EXTRACTION_FAILED_REASON)
    if inp.scenario == ScenarioFamily.NONE_DETECTED:
        return _insufficient(NONE_DETECTED_REASON)
    if inp.confidence < MIN_CONFIDENCE:
        return _insufficient(LOW_CONFIDENCE_REASON)

    count = inp.indicators.count
    if count == 0:
        return _insufficient(NO_INDICATOR_REASON)

    # Known và variant cần đủ MIN_INDICATORS chỉ báo, cùng ngưỡng với novel. Một chỉ báo kèm
    # độ tương đồng cao không đủ để gắn nhãn chiến dịch đã biết.
    best = _best(inp.candidates) if inp.matching_available and count >= MIN_INDICATORS else None
    if best is not None:
        if best.score >= thresholds.known and (
            best.entity_overlap or _similarity(best) >= thresholds.strong
        ):
            return Decision(
                status=AnalysisStatus.KNOWN_CAMPAIGN,
                risk=RiskLevel.HIGH,
                scenario=inp.scenario,
                reason=KNOWN_REASON,
                matched=best,
            )
        if (
            thresholds.variant_enabled
            and thresholds.variant <= best.score < thresholds.known
            and (best.scenario_match or best.shared_tactic)
            and best.has_difference
        ):
            return Decision(
                status=AnalysisStatus.KNOWN_CAMPAIGN_VARIANT,
                risk=_risk(count, inp.reported_entity),
                scenario=inp.scenario,
                reason=VARIANT_REASON,
                matched=best,
            )

    if count >= MIN_INDICATORS:
        return Decision(
            status=AnalysisStatus.NOVEL_CANDIDATE,
            risk=_risk(count, inp.reported_entity),
            scenario=inp.scenario,
            reason=NOVEL_REASON,
        )
    return _insufficient(
        FEW_INDICATORS_REASON.format(count=count, minimum=MIN_INDICATORS),
    )
