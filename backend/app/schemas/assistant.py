"""Schema trợ lý hỏi đáp có grounding (Bro sở hữu, `api/assistant.py`)."""

from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ChatMessage(_Strict):
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(_Strict):
    """Phạm vi hỏi: đúng một trong `report_id` hoặc `campaign_id`."""

    session_id: str | None = None
    report_id: str | None = None
    campaign_id: str | None = None
    message: str = Field(min_length=1, max_length=1000)

    @model_validator(mode="after")
    def _exactly_one_scope(self) -> Self:
        if (self.report_id is None) == (self.campaign_id is None):
            raise ValueError("cần đúng một trong report_id hoặc campaign_id")
        return self


class ChatCitation(_Strict):
    kind: Literal["evidence_span", "campaign", "knowledge"]
    ref: str
    snippet: str


class ChatResponse(_Strict):
    session_id: str
    reply: str
    citations: list[ChatCitation] = Field(default_factory=list)
    is_grounded: bool
