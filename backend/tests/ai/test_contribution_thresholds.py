"""apply_min_reporters và coarsen: ngưỡng k ≥ 5 cho thống kê đóng góp (kiro.md §4 mục 10, D8).

`AggregateKey` không băm được (model Pydantic không frozen), nên phần ngưỡng dùng khóa chuỗi.
Hàm không phụ thuộc kiểu khóa.
"""

from __future__ import annotations

from app.ai.privacy.thresholds import (
    MIN_REPORTERS,
    aggregate_key_tuple,
    apply_min_reporters,
    coarsen,
)
from app.schemas.ai_enums import AudienceGroup, ScenarioFamily
from app.schemas.contribution import AggregateKey


def _key(
    region: str | None = "HN",
    audience: AudienceGroup | None = AudienceGroup.STUDENT,
) -> AggregateKey:
    return AggregateKey(
        period="30d",
        scenario_family=ScenarioFamily.LOAN_SCAM,
        region_code=region,
        audience_group=audience,
    )


def test_threshold_is_five() -> None:
    assert MIN_REPORTERS == 5


def test_count_below_threshold_is_hidden() -> None:
    assert apply_min_reporters({"a": 4}) == {"a": None}


def test_count_exactly_at_threshold_is_shown() -> None:
    assert apply_min_reporters({"a": 5}) == {"a": 5}


def test_mixed_keys_hide_only_small_counts() -> None:
    counts = {"zero": 0, "four": 4, "five": 5, "twelve": 12}
    assert apply_min_reporters(counts) == {"zero": None, "four": None, "five": 5, "twelve": 12}


def test_k_cannot_go_below_five() -> None:
    # Quyết định 11: ngưỡng thực tế là max(k, 5). k=3 không hạ được ngưỡng xuống dưới 5.
    assert apply_min_reporters({"a": 4}, k=3) == {"a": None}
    assert apply_min_reporters({"a": 5}, k=3) == {"a": 5}
    assert apply_min_reporters({"a": 9}, k=10) == {"a": None}


def test_aggregate_keys_become_tuples_and_keep_threshold() -> None:
    # Quyết định 12B: AggregateKey không băm được, đổi sang tuple để dùng làm khóa dict.
    key_big = _key(region="HN", audience=None)
    key_small = _key(region="DN", audience=None)
    result = apply_min_reporters([(key_big, 7), (key_small, 2)])
    assert result == {
        aggregate_key_tuple(key_big): 7,
        aggregate_key_tuple(key_small): None,
    }


def test_coarsen_drops_audience_group_first() -> None:
    coarser = coarsen(_key(region="HN", audience=AudienceGroup.STUDENT))
    assert coarser == _key(region="HN", audience=None)


def test_coarsen_then_drops_region_code() -> None:
    coarser = coarsen(_key(region="HN", audience=None))
    assert coarser == _key(region=None, audience=None)


def test_coarsen_returns_none_when_no_further_level() -> None:
    assert coarsen(_key(region=None, audience=None)) is None


def test_coarsen_keeps_period_and_scenario() -> None:
    coarser = coarsen(_key(region="HN", audience=AudienceGroup.ELDERLY))
    assert coarser is not None
    assert coarser.period == "30d"
    assert coarser.scenario_family == ScenarioFamily.LOAN_SCAM
