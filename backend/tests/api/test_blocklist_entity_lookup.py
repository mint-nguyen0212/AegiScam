"""PgEntityLookup cài Protocol EntityLookup. Không gọi LLM, không gọi mạng (kiro §4 mục 9)."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import UTC, datetime

from app.repositories.blocklist import BlocklistKey, BlocklistRecord
from app.schemas.ai_enums import BlocklistStatus, EntityType
from app.schemas.analysis import ExtractedEntity
from app.services.entity_lookup import PgEntityLookup

NOW = datetime(2026, 10, 15, 14, 30, tzinfo=UTC)


class FakeReader:
    """Repository giả: ghi lại các lần tra cứu và trả đúng dòng đã cài sẵn."""

    def __init__(self, records: list[BlocklistRecord] | None = None) -> None:
        self._records = {(r.entity_type, r.normalized_value): r for r in records or []}
        self.calls: list[list[BlocklistKey]] = []

    async def find_many(self, keys: Iterable[BlocklistKey]) -> dict[BlocklistKey, BlocklistRecord]:
        key_list = list(keys)
        self.calls.append(key_list)
        return {key: self._records[key] for key in key_list if key in self._records}


def _record(
    entity_type: EntityType,
    value: str,
    status: BlocklistStatus,
    campaign_id: str | None = None,
) -> BlocklistRecord:
    return BlocklistRecord(
        entity_type=entity_type,
        normalized_value=value,
        display_value=value,
        status=status,
        report_count=3,
        first_reported_at=NOW,
        last_reported_at=NOW,
        campaign_id=campaign_id,
        is_sample=True,
    )


def _entity(entity_type: EntityType, value: str, role: str = "suspect") -> ExtractedEntity:
    return ExtractedEntity.model_validate({"type": entity_type, "value": value, "role": role})


async def test_suspect_phone_reported_returns_status_and_campaign() -> None:
    reader = FakeReader(
        [
            _record(
                EntityType.PHONE, "0900000201", BlocklistStatus.REPORTED, "bank-xac-minh-tai-khoan"
            )
        ]
    )
    [resolved] = await PgEntityLookup(reader).resolve(
        [_entity(EntityType.PHONE, "+84 900 000 201")]
    )
    assert resolved.valid is True
    assert resolved.type is EntityType.PHONE
    assert resolved.normalized_value == "0900000201"
    assert resolved.role == "suspect"
    assert resolved.blocklist_status is BlocklistStatus.REPORTED
    assert resolved.campaign_ids == ["bank-xac-minh-tai-khoan"]


async def test_suspect_pending_verification_without_campaign() -> None:
    reader = FakeReader(
        [_record(EntityType.PHONE, "0900000301", BlocklistStatus.PENDING_VERIFICATION)]
    )
    [resolved] = await PgEntityLookup(reader).resolve([_entity(EntityType.PHONE, "0900000301")])
    assert resolved.blocklist_status is BlocklistStatus.PENDING_VERIFICATION
    assert resolved.campaign_ids == []


async def test_suspect_not_in_blocklist_is_no_report_found() -> None:
    reader = FakeReader()
    [resolved] = await PgEntityLookup(reader).resolve(
        [_entity(EntityType.BANK_ACCOUNT, "9999 1111 2222")]
    )
    assert resolved.valid is True
    assert resolved.normalized_value == "999911112222"
    assert resolved.blocklist_status is BlocklistStatus.NO_REPORT_FOUND
    assert resolved.campaign_ids == []


async def test_url_entity_is_normalized_to_domain_and_matched() -> None:
    reader = FakeReader(
        [_record(EntityType.DOMAIN, "congtac-nhanh.example", BlocklistStatus.REPORTED)]
    )
    [resolved] = await PgEntityLookup(reader).resolve(
        [_entity(EntityType.URL, "https://Congtac-Nhanh.example/login?x=1")]
    )
    assert resolved.type is EntityType.DOMAIN
    assert resolved.normalized_value == "congtac-nhanh.example"
    assert resolved.blocklist_status is BlocklistStatus.REPORTED
    assert reader.calls == [[(EntityType.DOMAIN, "congtac-nhanh.example")]]


async def test_domain_entity_with_uppercase_matches_same_key() -> None:
    reader = FakeReader(
        [_record(EntityType.DOMAIN, "daydon-tmdt.example", BlocklistStatus.REPORTED)]
    )
    [resolved] = await PgEntityLookup(reader).resolve(
        [_entity(EntityType.DOMAIN, "DAYDON-TMDT.example")]
    )
    assert resolved.blocklist_status is BlocklistStatus.REPORTED


async def test_invalid_phone_is_not_valid_and_skips_lookup() -> None:
    reader = FakeReader()
    [resolved] = await PgEntityLookup(reader).resolve([_entity(EntityType.PHONE, "abc")])
    assert resolved.valid is False
    assert resolved.normalized_value == ""
    assert resolved.role == "suspect"
    assert reader.calls == []


async def test_invalid_url_keeps_domain_type_and_is_not_valid() -> None:
    reader = FakeReader()
    [resolved] = await PgEntityLookup(reader).resolve(
        [_entity(EntityType.URL, "javascript:alert(1)")]
    )
    assert resolved.valid is False
    assert resolved.type is EntityType.DOMAIN
    assert reader.calls == []


async def test_other_role_is_masked_not_stored_raw_and_not_looked_up() -> None:
    reader = FakeReader([_record(EntityType.PHONE, "0912345678", BlocklistStatus.REPORTED)])
    [resolved] = await PgEntityLookup(reader).resolve(
        [_entity(EntityType.PHONE, "0912345678", role="other")]
    )
    assert resolved.role == "other"
    assert resolved.valid is True
    assert "0912345678" not in resolved.normalized_value
    assert resolved.normalized_value.endswith("78")
    assert resolved.blocklist_status is BlocklistStatus.NO_REPORT_FOUND
    assert resolved.campaign_ids == []
    assert reader.calls == []


async def test_invalid_other_role_is_not_valid_and_keeps_role() -> None:
    reader = FakeReader()
    [resolved] = await PgEntityLookup(reader).resolve(
        [_entity(EntityType.BANK_ACCOUNT, "12", role="other")]
    )
    assert resolved.valid is False
    assert resolved.role == "other"
    assert reader.calls == []


async def test_mixed_batch_keeps_input_order_and_queries_once() -> None:
    reader = FakeReader(
        [
            _record(
                EntityType.PHONE, "0900000201", BlocklistStatus.REPORTED, "bank-canh-bao-giao-dich"
            ),
            _record(EntityType.DOMAIN, "congtac-nhanh.example", BlocklistStatus.REPORTED),
        ]
    )
    entities = [
        _entity(EntityType.PHONE, "0900000201"),
        _entity(EntityType.URL, "https://congtac-nhanh.example/"),
        _entity(EntityType.PHONE, "0912345678", role="other"),
        _entity(EntityType.BANK_ACCOUNT, "12"),
        _entity(EntityType.BANK_ACCOUNT, "999912345678"),
    ]
    resolved = await PgEntityLookup(reader).resolve(entities)

    assert [r.type for r in resolved] == [
        EntityType.PHONE,
        EntityType.DOMAIN,
        EntityType.PHONE,
        EntityType.BANK_ACCOUNT,
        EntityType.BANK_ACCOUNT,
    ]
    assert [r.valid for r in resolved] == [True, True, True, False, True]
    assert [r.role for r in resolved] == ["suspect", "suspect", "other", "suspect", "suspect"]
    assert resolved[0].campaign_ids == ["bank-canh-bao-giao-dich"]
    assert resolved[1].blocklist_status is BlocklistStatus.REPORTED
    assert resolved[4].blocklist_status is BlocklistStatus.NO_REPORT_FOUND
    assert len(reader.calls) == 1
    assert set(reader.calls[0]) == {
        (EntityType.PHONE, "0900000201"),
        (EntityType.DOMAIN, "congtac-nhanh.example"),
        (EntityType.BANK_ACCOUNT, "999912345678"),
    }


async def test_empty_input_returns_empty_without_lookup() -> None:
    reader = FakeReader()
    assert await PgEntityLookup(reader).resolve([]) == []
    assert reader.calls == []
