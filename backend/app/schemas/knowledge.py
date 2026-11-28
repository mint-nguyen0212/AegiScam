"""Schema thư viện kiến thức (Teammate sở hữu, P1, kiro.md §8 và D9)."""

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.ai_enums import ScenarioFamily

SLUG_PATTERN = r"^[a-z0-9]+(?:-[a-z0-9]+)*$"


class KnowledgeTopicSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    slug: str = Field(pattern=SLUG_PATTERN, max_length=100)
    title: str
    scenario_family: ScenarioFamily
    summary: str


class KnowledgeTopic(KnowledgeTopicSummary):
    """Nội dung đầy đủ của một chủ đề. Frontend render markdown an toàn, không cho HTML thô."""

    body_markdown: str
    is_sample: bool
