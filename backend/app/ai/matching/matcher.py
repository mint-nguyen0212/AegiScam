"""Đối chiếu một report với campaign đã duyệt (B-09, kiro.md D2, D3, D4).

Luồng:
1. Kiểm tra model và số chiều embedding đang cấu hình có khớp với dữ liệu đã lưu không. Không
   khớp, hoặc không xác định được, thì bỏ so khớp vector (`matching_unavailable`).
2. Embed văn bản đã che của report. Lỗi `ProviderError` cũng bỏ so khớp vector. Không chuyển
   sang provider khác (D4).
3. Lấy campaign theo cosine và campaign được trỏ tới bởi thực thể `suspect` hợp lệ.
4. Chấm điểm: score = W_SIMILARITY*sim + W_ENTITY*trùng_thực_thể + W_SCENARIO*cùng_nhóm, rồi
   nêu điểm giống và điểm khác để hiển thị.

Matcher không ghi DB, không gọi mạng ngoài provider, và không quyết định trạng thái. Việc quyết
định nằm ở `app.ai.decision.rules`.
"""

import logging
import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Final

from app.ai.decision.config import (
    MAX_POINTS,
    PHRASE_SIMILARITY_MIN,
    W_ENTITY,
    W_SCENARIO,
    W_SIMILARITY,
)
from app.ai.decision.rules import Candidate
from app.ai.interfaces import CampaignCandidate, CampaignRepository, LLMProvider
from app.ai.matching.embedding_text import ReportProfile, report_embedding_text, scenario_label
from app.ai.matching.repository_memory import CampaignRecord
from app.ai.providers.errors import ProviderError
from app.schemas.analysis import ResolvedEntity

SEARCH_LIMIT: Final = 50
REASON_MODEL_MISMATCH: Final = "model_mismatch"
REASON_EMBED_ERROR: Final = "embed_error"

_TOKEN = re.compile(r"\w+")
_MIN_TOKEN_LEN: Final = 3

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class MatchResult:
    """Kết quả đối chiếu. `candidates` đã sắp xếp theo điểm giảm dần."""

    available: bool
    reason: str | None
    candidates: tuple[Candidate, ...] = ()


def declared_embedding_spec(campaigns: object) -> tuple[str, int] | None:
    """(model, dim) mà repository khai báo. None nếu repository không khai báo.

    `CampaignRepository` trong Protocol chưa có hai trường này (xem câu hỏi contract trong báo
    cáo B-09). Khi thiếu, matcher coi như không khớp và không so sánh vector (fail closed).
    """
    model = getattr(campaigns, "embedding_model", None)
    dim = getattr(campaigns, "embedding_dim", None)
    if isinstance(model, str) and isinstance(dim, int) and not isinstance(dim, bool):
        return model, dim
    return None


def _tokens(text: str) -> set[str]:
    return {word for word in _TOKEN.findall(text.lower()) if len(word) >= _MIN_TOKEN_LEN}


def similar_phrase(a: str, b: str) -> bool:
    """Hai cụm giống nhau khi Jaccard trên tập từ đạt PHRASE_SIMILARITY_MIN."""
    tokens_a = _tokens(a)
    tokens_b = _tokens(b)
    if not tokens_a or not tokens_b:
        return False
    overlap = len(tokens_a & tokens_b) / len(tokens_a | tokens_b)
    return overlap >= PHRASE_SIMILARITY_MIN


def _campaign_items(campaign: CampaignCandidate) -> tuple[str, ...]:
    # Chỉ bản bộ nhớ có thủ thuật và hành động. Repository khác trả về rỗng, nên không so
    # điểm khác theo từng cụm (điểm khác khi đó chỉ dựa vào nhóm và thực thể).
    if isinstance(campaign, CampaignRecord):
        return tuple(campaign.psychological_tactics) + tuple(campaign.requested_actions)
    return ()


def _compare(
    profile: ReportProfile,
    campaign: CampaignCandidate,
    *,
    entity_overlap: bool,
    has_entities: bool,
    scenario_match: bool,
) -> tuple[bool, tuple[str, ...], tuple[str, ...]]:
    """(có thủ thuật tương tự, điểm giống, điểm khác). Chuỗi tiếng Việt để hiển thị."""
    shared: list[str] = []
    different: list[str] = []

    if scenario_match:
        shared.append(f"Cùng nhóm kịch bản: {scenario_label(profile.scenario)}")
    else:
        different.append(
            "Nhóm kịch bản khác: báo cáo thuộc "
            f"{scenario_label(profile.scenario)}, chiến dịch thuộc "
            f"{scenario_label(campaign.scenario_family)}"
        )

    if entity_overlap:
        shared.append("Có thực thể nghi ngờ trùng với chiến dịch đã biết")
    elif has_entities:
        different.append("Thực thể nghi ngờ trong báo cáo chưa thấy trong chiến dịch này")

    items = _campaign_items(campaign)
    shared_tactic = False
    if items:
        for report_item in (*profile.tactics, *profile.actions):
            match = next((item for item in items if similar_phrase(report_item, item)), None)
            if match is None:
                different.append(f"Điểm khác trong báo cáo: {report_item}")
            else:
                shared_tactic = True
                shared.append(f"Thủ thuật hoặc hành động tương tự: {match}")

    return shared_tactic, _unique(shared)[:MAX_POINTS], _unique(different)[:MAX_POINTS]


def _unique(items: Sequence[str]) -> tuple[str, ...]:
    return tuple(dict.fromkeys(items))


def _score(
    campaign: CampaignCandidate,
    profile: ReportProfile,
    entity_ids: frozenset[str],
    has_entities: bool,
) -> Candidate:
    sim = campaign.similarity
    sim_part = 0.0 if sim is None else min(max(sim, 0.0), 1.0)
    entity_overlap = campaign.campaign_id in entity_ids
    scenario_match = campaign.scenario_family == profile.scenario
    shared_tactic, shared, different = _compare(
        profile,
        campaign,
        entity_overlap=entity_overlap,
        has_entities=has_entities,
        scenario_match=scenario_match,
    )
    score = W_SIMILARITY * sim_part + W_ENTITY * entity_overlap + W_SCENARIO * scenario_match

    basis: list[str] = []
    if sim is not None:
        basis.append("Nội dung tương đồng với mô tả chiến dịch")
    if entity_overlap:
        basis.append("Trùng thực thể trong Blocklist")
    if scenario_match:
        basis.append("Cùng nhóm kịch bản")
    if shared_tactic:
        basis.append("Thủ thuật hoặc hành động tương tự")

    return Candidate(
        campaign_id=campaign.campaign_id,
        title=campaign.title,
        score=round(score, 6),
        similarity=None if sim is None else round(sim_part, 6),
        entity_overlap=entity_overlap,
        scenario_match=scenario_match,
        shared_tactic=shared_tactic,
        has_difference=bool(different),
        basis=tuple(basis),
        shared_points=shared,
        different_points=different,
    )


def _rank_key(candidate: Candidate) -> tuple[float, float, str]:
    return (-candidate.score, -(candidate.similarity or 0.0), candidate.campaign_id)


class CampaignMatcher:
    def __init__(self, *, provider: LLMProvider, campaigns: CampaignRepository) -> None:
        self._provider = provider
        self._campaigns = campaigns

    async def match(
        self,
        profile: ReportProfile,
        suspects: Sequence[ResolvedEntity],
    ) -> MatchResult:
        """Đối chiếu `profile` với campaign đã duyệt. `suspects` là thực thể `suspect` đã tra."""
        spec = declared_embedding_spec(self._campaigns)
        if spec != (self._provider.embedding_model, self._provider.embedding_dim):
            logger.warning("matching_unavailable ly_do=%s", REASON_MODEL_MISMATCH)
            return MatchResult(available=False, reason=REASON_MODEL_MISMATCH)

        try:
            vectors = await self._provider.embed([report_embedding_text(profile)])
        except ProviderError as exc:
            logger.warning(
                "matching_unavailable ly_do=%s loi=%s", REASON_EMBED_ERROR, type(exc).__name__
            )
            return MatchResult(available=False, reason=REASON_EMBED_ERROR)
        if len(vectors) != 1 or len(vectors[0]) != self._provider.embedding_dim:
            logger.warning("matching_unavailable ly_do=%s", REASON_EMBED_ERROR)
            return MatchResult(available=False, reason=REASON_EMBED_ERROR)

        hits = await self._campaigns.search_similar(
            vectors[0], profile.scenario.value, SEARCH_LIMIT
        )
        by_id: dict[str, CampaignCandidate] = {hit.campaign_id: hit for hit in hits}
        entity_ids = frozenset(
            campaign_id
            for entity in suspects
            if entity.valid and entity.role == "suspect"
            for campaign_id in entity.campaign_ids
        )
        missing = sorted(entity_ids - by_id.keys())
        if missing:
            for campaign in await self._campaigns.get_campaigns(missing):
                by_id.setdefault(campaign.campaign_id, campaign)

        has_entities = any(entity.valid for entity in suspects)
        scored = [_score(c, profile, entity_ids, has_entities) for c in by_id.values()]
        scored.sort(key=_rank_key)
        return MatchResult(available=True, reason=None, candidates=tuple(scored))
