"""Ngưỡng k ≥ 5 và gộp cấp cho số liệu đóng góp cộng đồng (kiro.md §4 mục 10, D8).

Một khóa có ít hơn k người báo cáo khác nhau thì số liệu bị ẩn (trả None), không hiện số nhỏ.
Khi cần gộp cấp, bỏ `audience_group` trước, rồi bỏ `region_code`.
"""

from __future__ import annotations

from collections.abc import Hashable, Iterable, Mapping
from typing import Any

from app.schemas.contribution import AggregateKey

MIN_REPORTERS = 5


def aggregate_key_tuple(key: AggregateKey) -> tuple[Any, ...]:
    """Dạng tuple của khóa gom nhóm. `AggregateKey` là model không băm được, nên không dùng làm
    khóa dict trực tiếp (quyết định 12B)."""
    return (key.period, key.scenario_family, key.region_code, key.audience_group)


def _hashable(key: Hashable) -> Hashable:
    if isinstance(key, AggregateKey):
        return aggregate_key_tuple(key)
    return key


def apply_min_reporters(
    counts: Mapping[Hashable, int] | Iterable[tuple[AggregateKey, int]],
    k: int = MIN_REPORTERS,
) -> dict[Hashable, int | None]:
    """Giữ số người báo cáo khi đạt ngưỡng. Khóa dưới ngưỡng trả None.

    Ngưỡng thực tế là max(k, MIN_REPORTERS): không hạ được dưới 5 (kiro.md §4 mục 10).
    Khóa `AggregateKey` được đổi sang tuple. Khóa khác giữ nguyên.
    """
    threshold = max(k, MIN_REPORTERS)
    pairs = counts.items() if isinstance(counts, Mapping) else counts
    return {_hashable(key): (count if count >= threshold else None) for key, count in pairs}


def coarsen(key: AggregateKey) -> AggregateKey | None:
    """Gộp khóa lên một cấp: bỏ `audience_group`, rồi bỏ `region_code`.

    Trả None khi không còn cấp nào để gộp. `period` và `scenario_family` giữ nguyên.
    """
    if key.audience_group is not None:
        return key.model_copy(update={"audience_group": None})
    if key.region_code is not None:
        return key.model_copy(update={"region_code": None})
    return None
