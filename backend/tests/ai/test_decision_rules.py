"""Quy tắc quyết định B-09 (hàm thuần, không I/O).

Known dùng DEFAULT_THRESHOLDS (giá trị calibrate). Variant dùng VT, có khoảng [variant, known) để
kiểm nhánh logic, không phụ thuộc việc calibrate trên dev đã làm khoảng đó rỗng hay chưa.
Điểm của ứng viên được tính sẵn ở đây, nên test kiểm đúng nhánh quyết định, không kiểm công thức
chấm điểm (đã kiểm trong test_matching_matcher).
"""

from app.ai.decision.config import (
    DEFAULT_THRESHOLDS,
    MIN_INDICATORS,
    W_ENTITY,
    W_SCENARIO,
    W_SIMILARITY,
    Thresholds,
)
from app.ai.decision.rules import Candidate, DecisionInput, Indicators, decide
from app.schemas.ai_enums import AnalysisStatus, RiskLevel, ScenarioFamily

T = DEFAULT_THRESHOLDS
VT = Thresholds(known=0.9, strong=0.95, variant=0.6, variant_enabled=True)


def _indicators(count: int) -> Indicators:
    flags = [index < count for index in range(4)]
    return Indicators(
        requested_action=flags[0],
        psychological_tactic=flags[1],
        suspect_entity=flags[2],
        suspicious_span=flags[3],
    )


def _candidate(**overrides: object) -> Candidate:
    values: dict[str, object] = {
        "campaign_id": "cv-don-hang-nhanh",
        "title": "Chiến dịch mẫu",
        "score": 0.0,
        "similarity": 0.0,
        "entity_overlap": False,
        "scenario_match": False,
        "shared_tactic": False,
        "has_difference": True,
    }
    values.update(overrides)
    return Candidate(**values)  # type: ignore[arg-type]


def _input(
    *,
    indicators: int = 2,
    candidates: tuple[Candidate, ...] = (),
    reported: bool = False,
    available: bool = True,
    scenario: ScenarioFamily | None = ScenarioFamily.FAKE_RECRUITMENT,
    confidence: float = 0.9,
    skipped: bool = False,
    extraction_ok: bool = True,
) -> DecisionInput:
    return DecisionInput(
        skipped=skipped,
        extraction_ok=extraction_ok,
        scenario=scenario,
        confidence=confidence,
        indicators=_indicators(indicators),
        reported_entity=reported,
        matching_available=available,
        candidates=candidates,
    )


# --- Điều kiện trả insufficient_evidence trước khi đối chiếu -----------------------------------


def test_skipped_content_is_insufficient() -> None:
    decision = decide(_input(skipped=True, scenario=None, extraction_ok=False))

    assert decision.status == AnalysisStatus.INSUFFICIENT_EVIDENCE
    assert decision.risk == RiskLevel.LOW
    assert decision.matched is None


def test_failed_extraction_is_insufficient() -> None:
    decision = decide(_input(extraction_ok=False, scenario=None))

    assert decision.status == AnalysisStatus.INSUFFICIENT_EVIDENCE


def test_none_detected_is_insufficient_with_low_risk_even_with_indicators() -> None:
    decision = decide(_input(indicators=3, scenario=ScenarioFamily.NONE_DETECTED))

    assert decision.status == AnalysisStatus.INSUFFICIENT_EVIDENCE
    assert decision.risk == RiskLevel.LOW
    assert decision.scenario == ScenarioFamily.NONE_DETECTED


def test_low_confidence_is_insufficient() -> None:
    decision = decide(_input(indicators=3, confidence=0.1))

    assert decision.status == AnalysisStatus.INSUFFICIENT_EVIDENCE


def test_zero_indicators_is_insufficient_even_with_high_similarity() -> None:
    strong = _candidate(score=0.95, similarity=0.95, entity_overlap=True, scenario_match=True)

    decision = decide(_input(indicators=0, candidates=(strong,)))

    assert decision.status == AnalysisStatus.INSUFFICIENT_EVIDENCE
    assert decision.matched is None


def test_one_indicator_is_insufficient_without_match() -> None:
    decision = decide(_input(indicators=MIN_INDICATORS - 1))

    assert decision.status == AnalysisStatus.INSUFFICIENT_EVIDENCE


def test_one_indicator_never_gives_known_even_with_perfect_similarity() -> None:
    perfect = _candidate(
        score=1.0, similarity=1.0, entity_overlap=True, scenario_match=True, shared_tactic=True
    )

    decision = decide(_input(indicators=MIN_INDICATORS - 1, candidates=(perfect,)))

    assert decision.status == AnalysisStatus.INSUFFICIENT_EVIDENCE
    assert decision.matched is None


# --- Novel candidate --------------------------------------------------------------------------


def test_two_indicators_without_candidates_is_novel_candidate() -> None:
    decision = decide(_input(indicators=MIN_INDICATORS))

    assert decision.status == AnalysisStatus.NOVEL_CANDIDATE
    assert decision.risk == RiskLevel.MEDIUM
    assert decision.matched is None


def test_three_indicators_raise_novel_candidate_to_high_risk() -> None:
    decision = decide(_input(indicators=3))

    assert decision.status == AnalysisStatus.NOVEL_CANDIDATE
    assert decision.risk == RiskLevel.HIGH


def test_reported_entity_raises_novel_candidate_to_high_risk() -> None:
    decision = decide(_input(indicators=MIN_INDICATORS, reported=True))

    assert decision.status == AnalysisStatus.NOVEL_CANDIDATE
    assert decision.risk == RiskLevel.HIGH


def test_low_similarity_alone_never_produces_a_status_from_matching() -> None:
    weak = _candidate(score=W_SIMILARITY * 0.2, similarity=0.2)

    decision = decide(_input(indicators=MIN_INDICATORS, candidates=(weak,)))

    assert decision.status == AnalysisStatus.NOVEL_CANDIDATE
    assert decision.matched is None


# --- known_campaign ---------------------------------------------------------------------------


def test_known_campaign_with_entity_overlap_and_high_score() -> None:
    best = _candidate(
        score=T.known,
        similarity=0.9,
        entity_overlap=True,
        scenario_match=True,
        shared_tactic=True,
    )

    decision = decide(_input(candidates=(best,)))

    assert decision.status == AnalysisStatus.KNOWN_CAMPAIGN
    assert decision.risk == RiskLevel.HIGH
    assert decision.matched == best


def test_known_campaign_by_strong_similarity_without_entity() -> None:
    best = _candidate(score=T.known, similarity=T.strong, scenario_match=True)

    decision = decide(_input(candidates=(best,)))

    assert decision.status == AnalysisStatus.KNOWN_CAMPAIGN


def test_high_similarity_below_known_score_is_not_known() -> None:
    below = _candidate(score=T.known - 0.01, similarity=1.0)

    decision = decide(_input(candidates=(below,)))

    assert decision.status != AnalysisStatus.KNOWN_CAMPAIGN


def test_entity_overlap_with_low_similarity_is_not_known() -> None:
    # Điểm thực tế của ca này: trùng thực thể + sim thấp + không cùng nhóm kịch bản.
    low_similarity = _candidate(
        score=W_ENTITY + W_SIMILARITY * 0.1,
        similarity=0.1,
        entity_overlap=True,
    )

    decision = decide(_input(candidates=(low_similarity,)))

    assert decision.status != AnalysisStatus.KNOWN_CAMPAIGN
    assert decision.status != AnalysisStatus.KNOWN_CAMPAIGN_VARIANT


def test_no_approved_candidate_never_gives_known_status() -> None:
    decision = decide(_input(indicators=3, reported=True, candidates=()))

    assert decision.status == AnalysisStatus.NOVEL_CANDIDATE
    assert decision.matched is None


def test_best_candidate_is_chosen_by_score_not_by_list_order() -> None:
    weaker = _candidate(campaign_id="bank-canh-bao-giao-dich", score=T.known - 0.05)
    best = _candidate(
        campaign_id="vay-nhanh-khong-the-chap",
        score=T.known,
        similarity=0.9,
        entity_overlap=True,
    )

    decision = decide(_input(candidates=(weaker, best)))

    assert decision.status == AnalysisStatus.KNOWN_CAMPAIGN
    assert decision.matched is not None
    assert decision.matched.campaign_id == "vay-nhanh-khong-the-chap"


# --- known_campaign_variant -------------------------------------------------------------------


def _variant_target() -> float:
    return (VT.variant + VT.known) / 2


def test_variant_with_same_scenario_and_difference() -> None:
    target = _variant_target()
    variant = _candidate(
        score=target,
        similarity=(target - W_SCENARIO) / W_SIMILARITY,
        scenario_match=True,
        has_difference=True,
    )

    decision = decide(_input(candidates=(variant,)), VT)

    assert decision.status == AnalysisStatus.KNOWN_CAMPAIGN_VARIANT
    assert decision.matched == variant


def test_variant_needs_a_difference_to_be_stated() -> None:
    no_difference = _candidate(score=_variant_target(), scenario_match=True, has_difference=False)

    decision = decide(_input(candidates=(no_difference,)), VT)

    assert decision.status == AnalysisStatus.NOVEL_CANDIDATE


def test_variant_needs_same_scenario_or_shared_tactic() -> None:
    unrelated = _candidate(score=_variant_target(), scenario_match=False, shared_tactic=False)

    decision = decide(_input(candidates=(unrelated,)), VT)

    assert decision.status == AnalysisStatus.NOVEL_CANDIDATE


def test_variant_by_shared_tactic_with_different_scenario() -> None:
    shared = _candidate(score=_variant_target(), scenario_match=False, shared_tactic=True)

    decision = decide(_input(candidates=(shared,)), VT)

    assert decision.status == AnalysisStatus.KNOWN_CAMPAIGN_VARIANT


def test_score_above_known_without_entity_or_strong_similarity_is_not_variant() -> None:
    # Điểm đạt known nhưng không trùng thực thể và sim dưới strong. Khoảng variant là
    # [variant, known), nên ca này không thành variant.
    borderline = _candidate(
        score=VT.known,
        similarity=VT.strong - 0.05,
        scenario_match=True,
        has_difference=True,
    )

    decision = decide(_input(candidates=(borderline,)), VT)

    assert decision.status == AnalysisStatus.NOVEL_CANDIDATE


def test_variant_band_is_empty_when_variant_equals_known() -> None:
    # Cấu hình production (variant = known) không cho ca nào thành variant.
    in_band = _candidate(score=T.known - 0.01, scenario_match=True, has_difference=True)

    decision = decide(_input(candidates=(in_band,)))

    assert decision.status != AnalysisStatus.KNOWN_CAMPAIGN_VARIANT


# --- Matching không khả dụng ------------------------------------------------------------------


def test_unavailable_matching_ignores_candidates() -> None:
    strong = _candidate(score=0.99, similarity=0.99, entity_overlap=True, scenario_match=True)

    decision = decide(_input(indicators=MIN_INDICATORS, candidates=(strong,), available=False))

    assert decision.status == AnalysisStatus.NOVEL_CANDIDATE
    assert decision.matched is None


def test_variant_stays_off_by_default_even_inside_variant_band() -> None:
    # Mặc định variant_enabled=False (quyết định 4B): điểm trong [variant, known) không gắn variant.
    thresholds = Thresholds(known=0.9, strong=0.95, variant=0.6)
    candidate = Candidate(
        campaign_id="c1",
        title="Chiến dịch",
        score=0.75,
        similarity=0.75,
        entity_overlap=False,
        scenario_match=True,
        shared_tactic=True,
        has_difference=True,
    )
    inp = DecisionInput(
        skipped=False,
        extraction_ok=True,
        scenario=ScenarioFamily.FAKE_RECRUITMENT,
        confidence=0.9,
        indicators=Indicators(True, True, False, True),
        reported_entity=False,
        matching_available=True,
        candidates=(candidate,),
    )

    decision = decide(inp, thresholds)

    assert decision.status == AnalysisStatus.NOVEL_CANDIDATE
