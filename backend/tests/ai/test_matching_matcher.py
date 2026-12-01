"""Đối chiếu campaign B-09 qua pipeline thật với repository trong bộ nhớ và provider giả.

Provider giả trả vector xác định, không gọi mạng. Repository nạp từ seed ghi trong tmp_path
(hoặc được dựng trực tiếp), nên không cần file seed thật và không cần DB.
"""

import json
import math
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from uuid import uuid4

import pytest

from app.ai.decision.config import (
    DEFAULT_THRESHOLDS,
    W_ENTITY,
    W_SCENARIO,
    W_SIMILARITY,
    Thresholds,
)
from app.ai.extraction.schema import ExtractionOutput
from app.ai.matching.embedding_text import ReportProfile, report_embedding_text
from app.ai.matching.repository_memory import CampaignRecord, InMemoryCampaignRepository
from app.ai.pipeline import RealPipeline
from app.ai.providers.errors import ProviderThrottled, ProviderUnavailable
from app.schemas.ai_enums import (
    AnalysisStatus,
    AudienceGroup,
    BlocklistStatus,
    CampaignStatus,
    EntityType,
    EvidenceKind,
    RiskLevel,
    ScenarioFamily,
)
from app.schemas.analysis import EvidenceInput, ExtractedEntity, ModelInfo, ReportInput
from app.services.entity_lookup import PgEntityLookup

MODEL = "fake-embed"
DIM = 4
CV_ID = "cv-don-hang-nhanh"
BANK_ID = "bank-xac-minh-tai-khoan"
SUSPECT_ACCOUNT = "999912345678"
TEXT = "Công ty đang tuyển cộng tác viên, nạp tiền vào tài khoản để nhận việc hôm nay."
THRESHOLDS = DEFAULT_THRESHOLDS


def _unit(similarity: float) -> list[float]:
    """Vector đơn vị có cosine = similarity với e0 = [1, 0, 0, 0]."""
    return [similarity, math.sqrt(1 - similarity * similarity), 0.0, 0.0]


E0 = [1.0, 0.0, 0.0, 0.0]
E3 = [0.0, 0.0, 0.0, 1.0]  # Không giống campaign nào.


def _campaign(campaign_id: str, family: ScenarioFamily, **overrides: Any) -> CampaignRecord:
    values: dict[str, Any] = {
        "campaign_id": campaign_id,
        "title": f"Chiến dịch {campaign_id} (dữ liệu mẫu)",
        "scenario_family": family,
        "summary": "Mẫu chiến dịch để kiểm thử đối chiếu.",
        "status": CampaignStatus.APPROVED,
        "psychological_tactics": ["Tạo niềm tin bằng khoản hoa hồng nhỏ"],
        "requested_actions": ["Chuyển tiền đặt cọc để kích hoạt tài khoản"],
    }
    values.update(overrides)
    return CampaignRecord(**values)


def _repo(
    records: list[CampaignRecord] | None = None,
    vectors: dict[str, list[float]] | None = None,
) -> InMemoryCampaignRepository:
    if records is None:
        records = [_campaign(CV_ID, ScenarioFamily.FAKE_RECRUITMENT)]
    if vectors is None:
        vectors = {record.campaign_id: E0 for record in records}
    return InMemoryCampaignRepository(records, vectors, embedding_model=MODEL, embedding_dim=DIM)


class FakeProvider:
    name = "fake:test-model"
    embedding_model = MODEL
    embedding_dim = DIM

    def __init__(
        self,
        output: ExtractionOutput,
        *,
        query: list[float] | None = None,
        embed_error: Exception | None = None,
        model: str = MODEL,
    ) -> None:
        self._output = output
        self._query = query if query is not None else E3
        self._embed_error = embed_error
        self.embedding_model = model
        self.embed_calls: list[list[str]] = []

    async def extract_json(self, **_: Any) -> ExtractionOutput:
        return self._output

    async def embed(self, texts: list[str]) -> list[list[float]]:
        self.embed_calls.append(list(texts))
        if self._embed_error is not None:
            raise self._embed_error
        return [list(self._query) for _ in texts]

    async def chat(self, **_: Any) -> str:
        raise AssertionError("pipeline không được gọi chat")


class FakeBlocklist:
    """Blocklist giả: thực thể trả về kèm campaign_id nếu có. Không có thực thể nào thì rỗng."""

    def __init__(
        self,
        records: dict[tuple[EntityType, str], str | None],
        status: BlocklistStatus = BlocklistStatus.REPORTED,
    ) -> None:
        self._records = records
        self._status = status

    async def find_many(self, keys: list[tuple[EntityType, str]]) -> dict[Any, Any]:
        result: dict[Any, Any] = {}
        for key in keys:
            if key in self._records:
                campaign_id = self._records[key]
                result[key] = SimpleNamespace(
                    status=self._status,
                    campaign_id=campaign_id,
                )
        return result


def _suspect(value: str = SUSPECT_ACCOUNT) -> ExtractedEntity:
    return ExtractedEntity(type=EntityType.BANK_ACCOUNT, value=value, role="suspect")


def _output(**overrides: Any) -> ExtractionOutput:
    base: dict[str, Any] = {
        "scenario_family": ScenarioFamily.FAKE_RECRUITMENT,
        "summary": "Tin nhắn mời nạp tiền để nhận việc.",
        "requested_actions": ["Chuyển tiền đặt cọc để kích hoạt tài khoản"],
        "psychological_tactics": ["Tạo niềm tin bằng khoản hoa hồng nhỏ"],
        "urgency": None,
        "target_audience": AudienceGroup.JOBSEEKER,
        "suspicious_spans": [],
        "entities": [_suspect()],
        "evidence_texts": [],
        "confidence": 0.9,
        "explanation": "Nội dung yêu cầu chuyển tiền để được nhận việc.",
        "recommendations": [],
        "limitations": [],
    }
    base.update(overrides)
    return ExtractionOutput(**base)


def _report(text: str = TEXT) -> ReportInput:
    return ReportInput(
        report_id=str(uuid4()),
        text=text,
        evidences=[
            EvidenceInput(evidence_id="ev-text", kind=EvidenceKind.TEXT, order=0, text=text)
        ],
    )


def _pipeline(
    provider: FakeProvider,
    repo: InMemoryCampaignRepository | None,
    blocklist: dict[tuple[EntityType, str], str | None] | None = None,
    thresholds: Thresholds = THRESHOLDS,
    status: BlocklistStatus = BlocklistStatus.REPORTED,
) -> RealPipeline:
    if blocklist is None:
        blocklist = {(EntityType.BANK_ACCOUNT, SUSPECT_ACCOUNT): CV_ID}
    return RealPipeline(
        provider=provider,  # type: ignore[arg-type]
        entity_lookup=PgEntityLookup(FakeBlocklist(blocklist, status)),  # type: ignore[arg-type]
        model_info=ModelInfo(provider="fake", model_id="test", mode="real", is_stub=False),
        campaigns=repo,
        thresholds=thresholds,
    )


# --- Trạng thái đầu ra theo nhóm (known, variant, novel, insufficient, legitimate) ------------


async def test_known_campaign_with_entity_and_similarity_returns_basis() -> None:
    provider = FakeProvider(_output(), query=_unit(0.95))

    result = await _pipeline(provider, _repo()).run(_report())

    assert result.analysis_status == AnalysisStatus.KNOWN_CAMPAIGN
    assert result.risk_level == RiskLevel.HIGH
    assert result.matched_campaigns, "known_campaign phải có campaign khớp"
    match = result.matched_campaigns[0]
    assert match.campaign_id == CV_ID
    assert match.similarity is not None and match.similarity > 0.9
    assert match.match_basis, "phải nêu căn cứ đối chiếu"
    assert result.flags == []
    assert any("đã duyệt" in item for item in result.limitations)


async def test_variant_states_shared_and_different_points() -> None:
    # Ngưỡng có khoảng [variant, known) để kiểm nhánh variant trong pipeline.
    variant_thresholds = Thresholds(known=0.9, strong=0.95, variant=0.6, variant_enabled=True)
    target = (variant_thresholds.variant + variant_thresholds.known) / 2
    similarity = (target - W_SCENARIO) / W_SIMILARITY
    output = _output(
        entities=[],
        psychological_tactics=["Thúc ép trong hôm nay"],
        requested_actions=["Gửi ảnh CCCD qua tin nhắn"],
    )
    provider = FakeProvider(output, query=_unit(similarity))

    result = await _pipeline(provider, _repo(), blocklist={}, thresholds=variant_thresholds).run(
        _report()
    )

    assert result.analysis_status == AnalysisStatus.KNOWN_CAMPAIGN_VARIANT
    match = result.matched_campaigns[0]
    assert match.campaign_id == CV_ID
    assert match.shared_points, "phải nêu điểm giống"
    assert match.different_points, "phải nêu điểm khác khi là variant"


async def test_novel_when_nothing_similar_and_two_indicators() -> None:
    output = _output(entities=[], psychological_tactics=["Thúc ép trong hôm nay"])
    provider = FakeProvider(output, query=E3)

    result = await _pipeline(provider, _repo(), blocklist={}).run(_report())

    assert result.analysis_status == AnalysisStatus.NOVEL_CANDIDATE
    assert result.matched_campaigns == []
    assert result.flags == []


async def test_one_indicator_with_low_similarity_is_insufficient() -> None:
    output = _output(
        entities=[],
        psychological_tactics=[],
        suspicious_spans=[],
        requested_actions=["Chuyển tiền đặt cọc để kích hoạt tài khoản"],
    )
    provider = FakeProvider(output, query=_unit(0.2))

    result = await _pipeline(provider, _repo(), blocklist={}).run(_report())

    assert result.analysis_status == AnalysisStatus.INSUFFICIENT_EVIDENCE
    assert result.matched_campaigns == []


async def test_legitimate_content_is_insufficient_without_embedding() -> None:
    output = _output(scenario_family=ScenarioFamily.NONE_DETECTED, entities=[])
    provider = FakeProvider(output, query=E0)

    result = await _pipeline(provider, _repo()).run(_report())

    assert result.analysis_status == AnalysisStatus.INSUFFICIENT_EVIDENCE
    assert result.scenario_family == ScenarioFamily.NONE_DETECTED
    assert result.risk_level == RiskLevel.LOW
    assert provider.embed_calls == []


# --- Ca biên ----------------------------------------------------------------------------------


async def test_entity_overlap_with_low_similarity_is_not_known() -> None:
    provider = FakeProvider(_output(), query=_unit(0.05))

    result = await _pipeline(provider, _repo()).run(_report())

    assert result.analysis_status != AnalysisStatus.KNOWN_CAMPAIGN
    assert result.analysis_status != AnalysisStatus.KNOWN_CAMPAIGN_VARIANT
    # Điểm thực tế: trùng thực thể + sim thấp nằm dưới ngưỡng variant.
    assert W_ENTITY + W_SIMILARITY * 0.05 < THRESHOLDS.known


async def test_draft_campaign_is_never_returned(tmp_path: Path) -> None:
    seed = tmp_path / "seed.json"
    seed.write_text(
        json.dumps(
            {
                "campaigns": [
                    _seed_row(CV_ID, "approved"),
                    _seed_row("cv-ban-nhap", "draft"),
                ],
                "embeddings": [
                    {"campaign_id": CV_ID, "model": MODEL, "dim": DIM, "vector": E0},
                    {"campaign_id": "cv-ban-nhap", "model": MODEL, "dim": DIM, "vector": E0},
                ],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    repo = InMemoryCampaignRepository.from_seed(seed)

    hits = await repo.search_similar(E0, None, 10)
    fetched = await repo.get_campaigns(["cv-ban-nhap"])

    assert [hit.campaign_id for hit in hits] == [CV_ID]
    assert fetched == []

    # Blocklist trỏ tới campaign nháp: vẫn không được trả và không tạo known_*.
    provider = FakeProvider(_output(), query=E0)
    blocklist = {(EntityType.BANK_ACCOUNT, SUSPECT_ACCOUNT): "cv-ban-nhap"}
    result = await _pipeline(provider, repo, blocklist=blocklist).run(_report())

    # Campaign đã duyệt khớp hợp lệ vẫn có thể được trả. Chỉ campaign nháp là không được trả.
    campaign_ids = [match.campaign_id for match in result.matched_campaigns]
    assert "cv-ban-nhap" not in campaign_ids
    assert all(match.campaign_id == CV_ID for match in result.matched_campaigns)


async def test_known_status_never_comes_from_similarity_alone() -> None:
    # Vector trùng hoàn toàn với campaign, không có thực thể trùng, chỉ 1 chỉ báo.
    output = _output(
        entities=[], requested_actions=["Chuyển tiền đặt cọc"], psychological_tactics=[]
    )
    provider = FakeProvider(output, query=E0)

    result = await _pipeline(provider, _repo(), blocklist={}).run(_report())

    assert result.analysis_status == AnalysisStatus.INSUFFICIENT_EVIDENCE
    assert result.matched_campaigns == []


# --- matching_unavailable ---------------------------------------------------------------------


async def test_embed_error_marks_matching_unavailable_without_500() -> None:
    provider = FakeProvider(_output(), embed_error=ProviderUnavailable("Voyage không trả lời"))

    result = await _pipeline(provider, _repo()).run(_report())

    assert "matching_unavailable" in result.flags
    assert any("Chưa đối chiếu được với chiến dịch đã biết" in item for item in result.limitations)
    assert result.analysis_status == AnalysisStatus.NOVEL_CANDIDATE
    assert result.matched_campaigns == []


async def test_embed_throttled_is_also_unavailable() -> None:
    provider = FakeProvider(_output(), embed_error=ProviderThrottled("bị giới hạn"))

    result = await _pipeline(provider, _repo()).run(_report())

    assert "matching_unavailable" in result.flags
    assert result.matched_campaigns == []


async def test_model_mismatch_disables_similarity_even_with_identical_vector() -> None:
    provider = FakeProvider(_output(), query=E0, model="model-khac")

    result = await _pipeline(provider, _repo()).run(_report())

    assert "matching_unavailable" in result.flags
    assert provider.embed_calls == [], "không khớp model thì không gửi embedding"
    assert result.analysis_status != AnalysisStatus.KNOWN_CAMPAIGN
    assert result.analysis_status != AnalysisStatus.KNOWN_CAMPAIGN_VARIANT


# --- Quyền riêng tư và văn bản embedding ------------------------------------------------------


async def test_embedding_text_has_no_raw_suspect_number() -> None:
    provider = FakeProvider(_output(), query=E0)

    await _pipeline(provider, _repo()).run(_report())

    assert provider.embed_calls, "phải có một lượt embed"
    for texts in provider.embed_calls:
        for text in texts:
            assert SUSPECT_ACCOUNT not in text


def test_report_embedding_text_masks_numbers_and_keeps_scenario() -> None:
    profile = ReportProfile(
        scenario=ScenarioFamily.FAKE_RECRUITMENT,
        summary=f"Chuyển tiền vào tài khoản {SUSPECT_ACCOUNT} để nhận việc.",
        tactics=("Thúc ép trong hôm nay",),
        actions=("Nạp tiền",),
        has_suspect_entity=True,
    )

    text = report_embedding_text(profile)

    assert SUSPECT_ACCOUNT not in text
    assert "Kịch bản: tuyển dụng giả" in text


# --- Repository trong bộ nhớ ------------------------------------------------------------------


async def test_search_ranks_by_similarity_and_scenario_family() -> None:
    records = [
        _campaign("bank-a", ScenarioFamily.BANK_OR_AUTHORITY_IMPERSONATION),
        _campaign("cv-a", ScenarioFamily.FAKE_RECRUITMENT),
    ]
    repo = _repo(records, {"bank-a": E0, "cv-a": _unit(0.5)})

    hits = await repo.search_similar(E0, ScenarioFamily.FAKE_RECRUITMENT.value, 10)

    assert [hit.campaign_id for hit in hits][0] == "cv-a"
    assert hits[0].similarity == pytest.approx(0.5)


def test_repository_rejects_wrong_dimension() -> None:
    with pytest.raises(ValueError):
        InMemoryCampaignRepository(
            [_campaign(CV_ID, ScenarioFamily.FAKE_RECRUITMENT)],
            {CV_ID: [1.0, 0.0]},
            embedding_model=MODEL,
            embedding_dim=DIM,
        )


def test_seed_with_two_models_is_rejected(tmp_path: Path) -> None:
    seed = tmp_path / "seed.json"
    seed.write_text(
        json.dumps(
            {
                "campaigns": [_seed_row(CV_ID, "approved")],
                "embeddings": [
                    {"campaign_id": CV_ID, "model": "a", "dim": DIM, "vector": E0},
                    {"campaign_id": CV_ID, "model": "b", "dim": DIM, "vector": E0},
                ],
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError):
        InMemoryCampaignRepository.from_seed(seed)


def _seed_row(campaign_id: str, status: str) -> dict[str, Any]:
    return {
        "id": campaign_id,
        "title": f"Chiến dịch {campaign_id} (dữ liệu mẫu)",
        "scenario_family": ScenarioFamily.FAKE_RECRUITMENT.value,
        "summary": "Mẫu chiến dịch để kiểm thử đối chiếu.",
        "status": status,
        "requested_actions": ["Chuyển tiền đặt cọc"],
        "psychological_tactics": ["Tạo niềm tin"],
        "indicators": [],
        "timeline": [],
        "audience_groups": [],
        "first_seen": None,
        "last_seen": None,
        "report_count": 0,
        "distinct_reporters": 0,
        "is_sample": True,
    }


async def test_pending_blocklist_entity_does_not_make_known_campaign() -> None:
    # Thực thể trùng campaign đã duyệt nhưng chỉ pending_verification: không được coi là known.
    # Similarity 0.7 dưới T_strong, nên nếu thực thể pending được tính thì điểm vẫn đạt known.
    provider = FakeProvider(_output(), query=_unit(0.7))
    result = await _pipeline(
        provider,
        _repo(),
        blocklist={(EntityType.BANK_ACCOUNT, SUSPECT_ACCOUNT): CV_ID},
        status=BlocklistStatus.PENDING_VERIFICATION,
    ).run(_report())

    assert result.analysis_status == AnalysisStatus.NOVEL_CANDIDATE
    assert result.matched_campaigns == []
