"""Ngưỡng k ≥ 5 và gộp cấp cho số liệu đóng góp cộng đồng (kiro.md §4 mục 10, D8).

Một khóa có ít hơn k người báo cáo khác nhau thì số liệu bị ẩn (trả None), không hiện số nhỏ.
Khi cần gộp cấp, bỏ `audience_group` trước, rồi bỏ `region_code`.
"""

from __future__ import annotations

from collections.abc import Hashable, Mapping

from app.schemas.contribution import AggregateKey

MIN_REPORTERS = 5


def apply_min_reporters[K: Hashable](
    counts: Mapping[K, int], k: int = MIN_REPORTERS
) -> dict[K, int | None]:
    """Giữ số người báo cáo khi đạt ngưỡng k. Khóa dưới ngưỡng trả None."""
    return {key: (count if count >= k else None) for key, count in counts.items()}


def coarsen(key: AggregateKey) -> AggregateKey | None:
    """Gộp khóa lên một cấp: bỏ `audience_group`, rồi bỏ `region_code`.

    Trả None khi không còn cấp nào để gộp. `period` và `scenario_family` giữ nguyên.
    """
    if key.audience_group is not None:
        return key.model_copy(update={"audience_group": None})
    if key.region_code is not None:
        return key.model_copy(update={"region_code": None})
    return None
