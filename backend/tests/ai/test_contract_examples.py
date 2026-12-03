"""Kiểm tra contract AI: enum (kiro.md §7), schema và ví dụ trong docs/contracts/examples."""

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.schemas.ai_enums import (
    AnalysisStatus,
    AudienceGroup,
    BlocklistStatus,
    CampaignStatus,
    ContributionStatus,
    EntityType,
    EvidenceKind,
    ReportStatus,
    RiskLevel,
    ScenarioFamily,
)
from app.schemas.analysis import AnalysisResult, ModelInfo
from app.schemas.assistant import ChatRequest, ChatResponse
from app.schemas.contribution import ContributeRequest, ContributeResponse

EXAMPLES_DIR = Path(__file__).resolve().parents[3] / "docs" / "contracts" / "examples"

EXPECTED_EXAMPLES: dict[str, type] = {
    "analysis_known_campaign.json": AnalysisResult,
    "analysis_known_variant.json": AnalysisResult,
    "analysis_novel_candidate.json": AnalysisResult,
    "analysis_insufficient_evidence.json": AnalysisResult,
    "analysis_legitimate.json": AnalysisResult,
    "assistant_chat_request.json": ChatRequest,
    "assistant_chat_response.json": ChatResponse,
    "contribute_request_accept.json": ContributeRequest,
    "contribute_request_decline.json": ContributeRequest,
    "contribute_response_received.json": ContributeResponse,
}


def _load(name: str) -> dict:
    return json.loads((EXAMPLES_DIR / name).read_text(encoding="utf-8"))


# --- Enum: giá trị chuỗi phải khớp kiro.md §7 ---

ENUM_VALUES = {
    AnalysisStatus: [
        "known_campaign",
        "known_campaign_variant",
        "novel_candidate",
        "insufficient_evidence",
    ],
    ReportStatus: ["processing", "completed", "failed"],
    BlocklistStatus: ["reported", "pending_verification", "no_report_found"],
    EntityType: ["url", "domain", "phone", "bank_account"],
    RiskLevel: ["low", "medium", "high"],
    EvidenceKind: ["text", "image"],
    ScenarioFamily: [
        "fake_recruitment",
        "bank_or_authority_impersonation",
        "investment_scam",
        "loan_scam",
        "advance_fee",
        "phishing_link",
        "other_scam",
        "none_detected",
    ],
    CampaignStatus: ["draft", "approved", "retired"],
    ContributionStatus: ["declined", "received", "pending_review", "approved", "rejected"],
    AudienceGroup: [
        "student",
        "office_worker",
        "elderly",
        "jobseeker",
        "small_business",
        "other",
    ],
}


@pytest.mark.parametrize(("enum_cls", "values"), list(ENUM_VALUES.items()))
def test_enum_values_match_steering(enum_cls: type, values: list[str]) -> None:
    assert [member.value for member in enum_cls] == values
    assert all(isinstance(member, str) for member in enum_cls)


# --- Ví dụ JSON: mỗi file phải validate thành công với đúng schema ---


AI_EXAMPLE_PREFIXES = ("analysis_", "assistant_", "contribute_")


def test_ai_example_files_match_expected() -> None:
    # Chỉ kiểm tra file ví dụ của AI. File của Teammate (report_, blocklist_, outbreak_,
    # knowledge_, error_) nằm cùng thư mục nhưng không thuộc phạm vi file này.
    present = sorted(
        p.name for p in EXAMPLES_DIR.glob("*.json") if p.name.startswith(AI_EXAMPLE_PREFIXES)
    )
    assert present == sorted(EXPECTED_EXAMPLES)


@pytest.mark.parametrize(("name", "model"), list(EXPECTED_EXAMPLES.items()))
def test_example_validates(name: str, model: type) -> None:
    model.model_validate(_load(name))


@pytest.mark.parametrize(
    "name",
    [n for n in EXPECTED_EXAMPLES if n.startswith("analysis_")],
)
def test_analysis_examples_are_labelled_stub(name: str) -> None:
    info = _load(name)["model_info"]
    assert info["mode"] == "stub"
    assert info["is_stub"] is True


def test_analysis_examples_cover_all_statuses_and_legit_case() -> None:
    statuses = {_load(n)["analysis_status"] for n in EXPECTED_EXAMPLES if n.startswith("analysis_")}
    assert statuses == {
        "known_campaign",
        "known_campaign_variant",
        "novel_candidate",
        "insufficient_evidence",
    }
    legit = AnalysisResult.model_validate(_load("analysis_legitimate.json"))
    assert legit.analysis_status == AnalysisStatus.INSUFFICIENT_EVIDENCE
    assert legit.risk_level == RiskLevel.LOW
    assert legit.scenario_family == ScenarioFamily.NONE_DETECTED


# --- Analysis: bất biến D1 và ModelInfo ---


def _valid_analysis_payload(**overrides: object) -> dict:
    payload = _load("analysis_insufficient_evidence.json")
    payload.update(overrides)
    return payload


def test_analysis_rejects_extra_fields() -> None:
    with pytest.raises(ValidationError):
        AnalysisResult.model_validate(_valid_analysis_payload(unexpected="x"))


def test_none_detected_requires_insufficient_evidence_and_low_risk() -> None:
    with pytest.raises(ValidationError):
        AnalysisResult.model_validate(
            _valid_analysis_payload(analysis_status="novel_candidate", risk_level="low")
        )
    with pytest.raises(ValidationError):
        AnalysisResult.model_validate(_valid_analysis_payload(risk_level="high"))


def test_known_campaign_requires_matched_campaign() -> None:
    payload = _valid_analysis_payload(
        analysis_status="known_campaign",
        scenario_family="fake_recruitment",
        matched_campaigns=[],
    )
    with pytest.raises(ValidationError):
        AnalysisResult.model_validate(payload)


def test_confidence_must_be_between_0_and_1() -> None:
    with pytest.raises(ValidationError):
        AnalysisResult.model_validate(_valid_analysis_payload(confidence=1.5))


def test_model_info_is_stub_must_match_mode() -> None:
    ModelInfo(provider="stub", model_id="stub", mode="stub", is_stub=True)
    ModelInfo(provider="bedrock", model_id="apac.amazon.nova-lite-v1:0", mode="real", is_stub=False)
    with pytest.raises(ValidationError):
        ModelInfo(provider="stub", model_id="stub", mode="stub", is_stub=False)
    with pytest.raises(ValidationError):
        ModelInfo(provider="bedrock", model_id="x", mode="real", is_stub=True)


def test_analysis_json_schema_title() -> None:
    assert AnalysisResult.model_json_schema()["title"] == "AnalysisResult"


# --- Assistant: đúng một trong report_id / campaign_id ---


def test_chat_request_accepts_report_scope() -> None:
    ChatRequest(report_id="11111111-1111-4111-8111-111111111111", message="Hỏi gì đó")


def test_chat_request_accepts_campaign_scope() -> None:
    ChatRequest(campaign_id="campaign-a", message="Hỏi gì đó")


def test_chat_request_rejects_both_scopes() -> None:
    with pytest.raises(ValidationError):
        ChatRequest(report_id="r1", campaign_id="c1", message="Hỏi")


def test_chat_request_rejects_no_scope() -> None:
    with pytest.raises(ValidationError):
        ChatRequest(message="Hỏi")


@pytest.mark.parametrize("message", ["", "x" * 1001])
def test_chat_request_message_length_bounds(message: str) -> None:
    with pytest.raises(ValidationError):
        ChatRequest(report_id="r1", message=message)


# --- Contribution ---


def test_contribute_request_consent_is_required() -> None:
    with pytest.raises(ValidationError):
        ContributeRequest.model_validate({"region_code": None, "audience_group": None})
