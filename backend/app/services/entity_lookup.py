"""`PgEntityLookup`: cài Protocol `EntityLookup` (ai/interfaces.py) trên Blocklist Postgres (T-06).

Chuẩn hóa từng thực thể, rồi tra Blocklist theo một lô. Không gọi LLM, không gọi mạng ngoài.
Thực thể `role="other"` (kiro.md D2) không được tra cứu và không giữ giá trị thô: giá trị được
che trong `normalized_value`, `blocklist_status` là `no_report_found` (không có tra cứu nào).
"""

from __future__ import annotations

from app.repositories.blocklist import BlocklistKey, BlocklistReader
from app.schemas.ai_enums import BlocklistStatus, EntityType
from app.schemas.analysis import ExtractedEntity, ResolvedEntity
from app.services.normalizers import EntityFormatError, normalize_entity


def _mask(value: str) -> str:
    """Che mọi ký tự trừ hai ký tự cuối. Giá trị ngắn thì che hết."""
    if len(value) <= 2:
        return "*" * len(value)
    return "*" * (len(value) - 2) + value[-2:]


def _invalid(entity: ExtractedEntity) -> ResolvedEntity:
    entity_type = (
        EntityType.DOMAIN if entity.type in (EntityType.URL, EntityType.DOMAIN) else entity.type
    )
    return ResolvedEntity(
        type=entity_type,
        normalized_value="",
        valid=False,
        role=entity.role,
        blocklist_status=BlocklistStatus.NO_REPORT_FOUND,
        campaign_ids=[],
    )


class PgEntityLookup:
    """Chuẩn hóa và tra Blocklist cho danh sách thực thể của một báo cáo."""

    def __init__(self, repository: BlocklistReader) -> None:
        self._repository = repository

    async def resolve(self, entities: list[ExtractedEntity]) -> list[ResolvedEntity]:
        results: list[ResolvedEntity | None] = [None] * len(entities)
        pending: list[tuple[int, BlocklistKey]] = []

        for index, entity in enumerate(entities):
            try:
                entity_type, normalized = normalize_entity(entity.type, entity.value)
            except EntityFormatError:
                results[index] = _invalid(entity)
                continue
            if entity.role == "suspect":
                pending.append((index, (entity_type, normalized)))
            else:
                results[index] = ResolvedEntity(
                    type=entity_type,
                    normalized_value=_mask(normalized),
                    valid=True,
                    role="other",
                    blocklist_status=BlocklistStatus.NO_REPORT_FOUND,
                    campaign_ids=[],
                )

        found = await self._repository.find_many([key for _, key in pending]) if pending else {}
        for index, key in pending:
            entity_type, normalized = key
            record = found.get(key)
            results[index] = ResolvedEntity(
                type=entity_type,
                normalized_value=normalized,
                valid=True,
                role="suspect",
                blocklist_status=record.status if record else BlocklistStatus.NO_REPORT_FOUND,
                campaign_ids=[record.campaign_id] if record and record.campaign_id else [],
            )

        return [resolved for resolved in results if resolved is not None]
