"""Bản giả và dữ liệu dựng sẵn cho test trợ lý (B-10). Không gọi mạng, không gọi LLM thật.

Không đặt tên bắt đầu bằng `test_` để pytest không thu thập file này.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from app.ai.interfaces import CampaignCandidate, StoredReport
from app.schemas.ai_enums import (
    AnalysisStatus,
    AudienceGroup,
    BlocklistStatus,
    CampaignStatus,
    EntityType,
    ReportStatus,
    RiskLevel,
    ScenarioFamily,
)
from app.schemas.analysis import (
    AnalysisResult,
    CampaignMatch,
    ModelInfo,
    ResolvedEntity,
    SuspiciousSpan,
)
from app.schemas.assistant import ChatMessage

REPORT_ID = "7f3c2a1e-5b9d-4e8a-9c21-3d6f0a8b1e47"
CAMPAIGN_ID = "cv-don-hang-nhanh"
SUSPECT_ACCOUNT = "999912345678"
SPAN_TEXT = "nạp 500.000 đ"


def make_result(
    report_id: str = REPORT_ID,
    *,
    summary: str = "Tin nhắn mời cộng tác viên, yêu cầu nạp 500.000 đ trước khi nhận việc.",
    analysis_status: AnalysisStatus = AnalysisStatus.NOVEL_CANDIDATE,
    matched_campaigns: list[CampaignMatch] | None = None,
    limitations: list[str] | None = None,
) -> AnalysisResult:
    """Kết quả phân tích mẫu, đã che PII như pipeline thật. Thực thể suspect được giữ nguyên."""
    return AnalysisResult(
        report_id=report_id,
        analysis_status=analysis_status,
        risk_level=RiskLevel.HIGH,
        scenario_family=ScenarioFamily.FAKE_RECRUITMENT,
        summary=summary,
        requested_actions=["Nạp tiền vào tài khoản"],
        psychological_tactics=["Thúc ép trong hôm nay"],
        urgency="hôm nay",
        target_audience=AudienceGroup.JOBSEEKER,
        suspicious_spans=[
            SuspiciousSpan(
                evidence_id="ev_text_01",
                text=SPAN_TEXT,
                reason="yêu cầu chuyển tiền trước",
            )
        ],
        entities=[
            ResolvedEntity(
                type=EntityType.BANK_ACCOUNT,
                normalized_value=SUSPECT_ACCOUNT,
                valid=True,
                role="suspect",
                blocklist_status=BlocklistStatus.NO_REPORT_FOUND,
                campaign_ids=[],
            )
        ],
        matched_campaigns=matched_campaigns or [],
        explanation="Nội dung yêu cầu chuyển tiền để được nhận việc.",
        recommendations=["Không chuyển tiền cho người gửi."],
        limitations=limitations or ["Kết quả chỉ hỗ trợ người xác minh."],
        flags=[],
        confidence=0.9,
        evidence_summaries=[],
        model_info=ModelInfo(provider="stub", model_id="stub", mode="stub", is_stub=True),
    )


def make_match() -> CampaignMatch:
    return CampaignMatch(
        campaign_id=CAMPAIGN_ID,
        title="Lừa cộng tác viên đẩy đơn hàng (dữ liệu mẫu)",
        similarity=0.82,
        match_basis=["entity", "scenario"],
        shared_points=["Cùng yêu cầu nạp tiền trước"],
        different_points=["Không nhắc hoa hồng"],
    )


def make_campaign(
    campaign_id: str = CAMPAIGN_ID,
    status: CampaignStatus = CampaignStatus.APPROVED,
) -> CampaignCandidate:
    return CampaignCandidate(
        campaign_id=campaign_id,
        title="Lừa cộng tác viên đẩy đơn hàng (dữ liệu mẫu)",
        scenario_family=ScenarioFamily.FAKE_RECRUITMENT,
        summary="Kẻ lừa đảo mời làm cộng tác viên đẩy đơn, yêu cầu nạp tiền trước.",
        entity_values=[SUSPECT_ACCOUNT],
        psychological_tactics=["Hứa hoa hồng cao"],
        requested_actions=["Nạp tiền để kích hoạt tài khoản"],
        status=status,
    )


def make_stored_report(
    report_id: str = REPORT_ID,
    *,
    status: ReportStatus = ReportStatus.COMPLETED,
    result: AnalysisResult | None = None,
) -> StoredReport:
    if status == ReportStatus.COMPLETED and result is None:
        result = make_result(report_id)
    return StoredReport(
        report_id=report_id,
        status=status,
        result=result if status == ReportStatus.COMPLETED else None,
        created_at=datetime(2026, 12, 1, 9, 0, tzinfo=UTC),
    )


class FakeChatProvider:
    """LLMProvider giả cho trợ lý. Ghi lại mọi lần gọi `chat`. Cài sẵn câu trả lời hoặc lỗi."""

    name = "fake-chat"
    embedding_model = "fake-embed"
    embedding_dim = 1024

    def __init__(self, reply: str = "", error: BaseException | None = None) -> None:
        self.reply = reply
        self.error = error
        self.calls: list[dict[str, Any]] = []

    async def extract_json(self, **_: Any) -> Any:
        raise AssertionError("trợ lý không được gọi extract_json")

    async def embed(self, texts: list[str]) -> list[list[float]]:
        raise AssertionError("trợ lý không được gọi embed")

    async def chat(self, *, system: str, messages: list[ChatMessage]) -> str:
        self.calls.append({"system": system, "messages": list(messages)})
        if self.error is not None:
            raise self.error
        return self.reply


class FakeChatStore:
    """ChatStore trong bộ nhớ. `load_history` trả `limit` tin nhắn gần nhất của đúng session."""

    def __init__(self) -> None:
        self.rows: list[tuple[str, str | None, str | None, ChatMessage]] = []
        self.loads: list[tuple[str, int]] = []

    async def load_history(self, session_id: str, limit: int) -> list[ChatMessage]:
        self.loads.append((session_id, limit))
        messages = [message for sid, _, _, message in self.rows if sid == session_id]
        return messages[-limit:]

    async def save_message(
        self,
        session_id: str,
        report_id: str | None,
        campaign_id: str | None,
        message: ChatMessage,
    ) -> None:
        self.rows.append((session_id, report_id, campaign_id, message))


class FakeReportReader:
    def __init__(self) -> None:
        self.reports: dict[str, StoredReport] = {}

    async def get_report(self, report_id: str) -> StoredReport | None:
        return self.reports.get(report_id)


class FakeCampaignRepository:
    """Chỉ trả campaign đã cài sẵn, như `get_campaigns` thật chỉ trả `approved` (kiro.md §6)."""

    embedding_model = "fake-embed"
    embedding_dim = 1024

    def __init__(self, campaigns: list[CampaignCandidate] | None = None) -> None:
        self.campaigns = {c.campaign_id: c for c in campaigns or []}

    async def search_similar(
        self, embedding: list[float], scenario_family: str | None, limit: int
    ) -> list[CampaignCandidate]:
        return []

    async def get_campaigns(self, ids: list[str]) -> list[CampaignCandidate]:
        return [self.campaigns[i] for i in ids if i in self.campaigns]
