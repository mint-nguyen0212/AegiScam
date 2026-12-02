"""Schema đóng góp cho thống kê tổng hợp theo chiến dịch (D12)."""

from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from app.schemas.ai_enums import ScenarioFamily
from app.schemas.contribution import AggregateKey, ContributeRequest, ContributionRecord

_TOKEN = "00000000-0000-4000-8000-000000000001"


def test_stats_consent_defaults_to_false_and_token_is_optional() -> None:
    request = ContributeRequest(consent=True)
    assert request.stats_consent is False
    assert request.reporter_token is None


def test_request_accepts_uuid_token() -> None:
    request = ContributeRequest(consent=True, stats_consent=True, reporter_token=_TOKEN)
    assert request.reporter_token == _TOKEN


@pytest.mark.parametrize("token", ["short", "x" * 65, "has space in token!", "a" * 15, "a;b" * 8])
def test_request_rejects_malformed_token(token: str) -> None:
    with pytest.raises(ValidationError):
        ContributeRequest(consent=True, reporter_token=token)


def _record(**overrides: object) -> ContributionRecord:
    base: dict[str, object] = {
        "report_id": "11111111-1111-4111-8111-111111111111",
        "consent": True,
        "masked_summary": "tóm tắt đã che",
        "scenario_family": ScenarioFamily.FAKE_RECRUITMENT,
        "created_at": datetime(2026, 12, 1, tzinfo=UTC),
    }
    return ContributionRecord.model_validate({**base, **overrides})


def test_record_defaults_never_count_towards_stats() -> None:
    record = _record()
    assert record.campaign_id is None
    assert record.reporter_hash is None
    assert record.stats_consent is False
    assert record.is_sample is False


def test_record_reporter_hash_must_be_sha256_hex() -> None:
    assert _record(reporter_hash="a" * 64).reporter_hash == "a" * 64
    for bad in ("A" * 64, "a" * 63, _TOKEN):
        with pytest.raises(ValidationError):
            _record(reporter_hash=bad)


def test_aggregate_key_carries_campaign_id() -> None:
    key = AggregateKey(period="30d", campaign_id="cv-don-hang-nhanh", region_code="29")
    assert key.campaign_id == "cv-don-hang-nhanh"
