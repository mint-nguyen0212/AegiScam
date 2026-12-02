"""Giao diện giữa phần AI (Bro) và nền tảng (Teammate). Nguồn: kiro.md §6.

Bro định nghĩa `AnalysisPipeline`, `LLMProvider`. Teammate cài `EntityLookup`, `CampaignRepository`,
`ReportReader`, `ChatStore`, `ContributionStore`. Tương tác chỉ qua các Protocol và schema này.
Thay đổi chữ ký cần PR contract có người kia duyệt.
"""

from datetime import datetime
from typing import Protocol

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.ai_enums import CampaignStatus, ReportStatus, ScenarioFamily
from app.schemas.analysis import (
    AnalysisResult,
    ExtractedEntity,
    ReportInput,
    ResolvedEntity,
)
from app.schemas.assistant import ChatMessage
from app.schemas.contribution import AggregateKey, ContributionRecord


class CampaignCandidate(BaseModel):
    """Campaign ứng viên khi đối chiếu. Chỉ gồm campaign `approved` (kiro.md §4 mục 6)."""

    model_config = ConfigDict(extra="forbid")

    campaign_id: str
    title: str
    scenario_family: ScenarioFamily
    summary: str
    similarity: float | None = None
    entity_values: list[str] = Field(default_factory=list)
    # Dùng để nêu điểm khác khi known_campaign_variant (kiro.md §7, B-09).
    psychological_tactics: list[str] = Field(default_factory=list)
    requested_actions: list[str] = Field(default_factory=list)
    status: CampaignStatus


class StoredReport(BaseModel):
    """Báo cáo đã lưu, trả cho `ReportReader.get_report`."""

    model_config = ConfigDict(extra="forbid")

    report_id: str
    status: ReportStatus
    result: AnalysisResult | None = None
    created_at: datetime


class AnalysisPipeline(Protocol):
    async def run(self, report: ReportInput) -> AnalysisResult: ...


class LLMProvider(Protocol):
    # Bắt buộc để pipeline so khớp vector và bật matching_unavailable khi
    # model không khớp (kiro.md D4).
    embedding_model: str
    embedding_dim: int

    async def extract_json(
        self,
        *,
        system: str,
        text: str | None,
        images: list[bytes],
        schema: type[BaseModel],
    ) -> BaseModel: ...

    async def embed(self, texts: list[str]) -> list[list[float]]: ...

    async def chat(self, *, system: str, messages: list[ChatMessage]) -> str: ...


class EntityLookup(Protocol):
    """Chuẩn hóa và tra Blocklist. Không gọi LLM, không gọi mạng (kiro.md §4 mục 9)."""

    async def resolve(self, entities: list[ExtractedEntity]) -> list[ResolvedEntity]: ...


class CampaignRepository(Protocol):
    # Model và số chiều embedding của các vector đã lưu. Pipeline so khớp với cấu hình hiện tại
    # (kiro.md D4). Không khớp thì bật matching_unavailable.
    embedding_model: str
    embedding_dim: int

    async def search_similar(
        self,
        embedding: list[float],
        scenario_family: str | None,
        limit: int,
    ) -> list[CampaignCandidate]: ...

    async def get_campaigns(self, ids: list[str]) -> list[CampaignCandidate]: ...


class ReportReader(Protocol):
    async def get_report(self, report_id: str) -> StoredReport | None: ...


class ChatStore(Protocol):
    async def load_history(self, session_id: str, limit: int) -> list[ChatMessage]: ...

    async def save_message(
        self,
        session_id: str,
        report_id: str | None,
        campaign_id: str | None,
        message: ChatMessage,
    ) -> None: ...


class ContributionStore(Protocol):
    async def save_contribution(self, contribution: ContributionRecord) -> None:
        """Lưu một đóng góp `received`. `campaign_id` chỉ được giữ nếu campaign còn `approved`."""
        ...

    async def count_distinct_reporters(self, key: AggregateKey) -> int:
        """Đếm số người báo cáo khác nhau (theo `reporter_hash`) trong các bản ghi đủ điều kiện
        thống kê (D12): `received`, có `stats_consent`, có `reporter_hash`. Không áp ngưỡng k."""
        ...
