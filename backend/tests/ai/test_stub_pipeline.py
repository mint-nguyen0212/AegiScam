"""Kiểm tra StubPipeline và build_pipeline (B-03, kiro.md §6 và D1)."""

import json
import logging
from pathlib import Path

import pytest

from app.ai import stub as stub_module
from app.ai.pipeline import build_pipeline
from app.ai.stub import StubPipeline, load_fixture, select_fixture
from app.schemas.ai_enums import AnalysisStatus, EvidenceKind, RiskLevel, ScenarioFamily
from app.schemas.analysis import AnalysisResult, EvidenceInput, ReportInput

REPORT_ID = "9d1f6c2e-3b7a-4e15-8c02-5a4b8e7d1f90"
FIXTURE_DIR = Path(stub_module.__file__).resolve().parent / "stub_fixtures"
EXAMPLES_DIR = Path(__file__).resolve().parents[3] / "docs" / "contracts" / "examples"

MARKER_CASES = [
    ("Tin nhắn thử #known", AnalysisStatus.KNOWN_CAMPAIGN),
    ("Tin nhắn thử #variant", AnalysisStatus.KNOWN_CAMPAIGN_VARIANT),
    ("Tin nhắn thử #novel", AnalysisStatus.NOVEL_CANDIDATE),
    ("Tin nhắn thử #insufficient", AnalysisStatus.INSUFFICIENT_EVIDENCE),
    ("Tin nhắn thử #legit", AnalysisStatus.INSUFFICIENT_EVIDENCE),
]


def _report(text: str | None = None, evidences: list[EvidenceInput] | None = None) -> ReportInput:
    return ReportInput(report_id=REPORT_ID, text=text, evidences=evidences or [])


@pytest.mark.parametrize(("text", "expected_status"), MARKER_CASES)
async def test_marker_selects_expected_status(text: str, expected_status: AnalysisStatus) -> None:
    result = await StubPipeline().run(_report(text))
    assert result.analysis_status == expected_status


@pytest.mark.parametrize(("text", "_status"), MARKER_CASES)
async def test_every_stub_result_is_labelled_and_valid(text: str, _status: AnalysisStatus) -> None:
    result = await StubPipeline().run(_report(text))
    assert result.model_info.is_stub is True
    assert result.model_info.mode == "stub"
    assert result.model_info.provider == "stub"
    assert "stub" in result.flags
    AnalysisResult.model_validate(result.model_dump(mode="json"))


async def test_legit_marker_follows_d1_rule() -> None:
    result = await StubPipeline().run(_report("Nội dung bình thường #legit"))
    assert result.analysis_status == AnalysisStatus.INSUFFICIENT_EVIDENCE
    assert result.risk_level == RiskLevel.LOW
    assert result.scenario_family == ScenarioFamily.NONE_DETECTED


async def test_no_marker_returns_novel_candidate() -> None:
    result = await StubPipeline().run(_report("Nội dung không có marker nào"))
    assert result.analysis_status == AnalysisStatus.NOVEL_CANDIDATE


async def test_report_id_follows_input() -> None:
    result = await StubPipeline().run(_report("#known"))
    assert result.report_id == REPORT_ID


async def test_marker_in_evidence_text_is_detected() -> None:
    evidence = EvidenceInput(
        evidence_id="ev_text_01",
        kind=EvidenceKind.TEXT,
        order=0,
        text="Ảnh chụp có nội dung #variant",
    )
    result = await StubPipeline().run(_report(evidences=[evidence]))
    assert result.analysis_status == AnalysisStatus.KNOWN_CAMPAIGN_VARIANT


async def test_image_only_report_without_marker_is_novel_candidate() -> None:
    evidence = EvidenceInput(
        evidence_id="ev_img_01",
        kind=EvidenceKind.IMAGE,
        order=0,
        data=b"\x89PNG\r\n\x1a\n",
        mime="image/png",
    )
    result = await StubPipeline().run(_report(evidences=[evidence]))
    assert result.analysis_status == AnalysisStatus.NOVEL_CANDIDATE


async def test_marker_match_is_case_insensitive() -> None:
    result = await StubPipeline().run(_report("Tin nhắn #KNOWN"))
    assert result.analysis_status == AnalysisStatus.KNOWN_CAMPAIGN


async def test_marker_priority_is_fixed_when_several_markers_present() -> None:
    assert select_fixture(_report("#legit và #known")) == "analysis_known_campaign.json"


def test_stub_fixtures_match_contract_examples() -> None:
    fixtures = sorted(p.name for p in FIXTURE_DIR.glob("*.json"))
    assert fixtures == sorted(
        [
            "analysis_insufficient_evidence.json",
            "analysis_known_campaign.json",
            "analysis_known_variant.json",
            "analysis_legitimate.json",
            "analysis_novel_candidate.json",
        ]
    )
    for name in fixtures:
        contract = json.loads((EXAMPLES_DIR / name).read_text(encoding="utf-8"))
        assert load_fixture(name) == contract, f"{name} lệch khỏi docs/contracts/examples"


async def test_stub_does_not_log_input_text(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    await StubPipeline().run(_report("Chuyển khoản gấp cho 0912345678 #known"))
    assert all("0912345678" not in record.getMessage() for record in caplog.records)


def test_build_pipeline_stub_accepts_none_deps() -> None:
    pipeline = build_pipeline(mode="stub", entity_lookup=None, campaigns=None)
    assert isinstance(pipeline, StubPipeline)


@pytest.mark.parametrize("mode", ["", "Stub", "STUB", "bedrock", " stub"])
def test_build_pipeline_rejects_unknown_mode(mode: str) -> None:
    with pytest.raises(ValueError, match="mode không hợp lệ"):
        build_pipeline(mode=mode, entity_lookup=None, campaigns=None)


def test_build_pipeline_real_never_returns_stub() -> None:
    # B-08: real cần provider và entity_lookup. Thiếu thì ném ValueError, không trả stub.
    with pytest.raises(ValueError, match="provider"):
        build_pipeline(mode="real", entity_lookup=None, campaigns=None)
