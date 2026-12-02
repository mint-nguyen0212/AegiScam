"""Dựng phản hồi bản đồ và thống kê khu vực từ số liệu thật (T-13, D12).

Đây là CHỖ DUY NHẤT áp ngưỡng k ≥ 5 cho thống kê khu vực (`apply_min_reporters`). Tỉnh/thành
dưới ngưỡng hoặc không có dữ liệu thì `count_hidden=true` và mọi số là null. Số thật của ô bị ẩn
không được đưa vào bất kỳ trường nào, kể cả `note`.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from datetime import UTC, date, datetime, timedelta, timezone
from typing import Final

from app.ai.privacy.thresholds import MIN_REPORTERS, apply_min_reporters
from app.repositories.outbreak_stats import RegionAggregate
from app.schemas.common import Period
from app.schemas.outbreaks import MapRegion, MapResponse, RegionStats
from app.services.regions import Region, all_regions

# Việt Nam không có giờ mùa hè, nên UTC+7 cố định tương đương Asia/Ho_Chi_Minh và không cần
# gói tzdata (Windows không có sẵn cơ sở dữ liệu múi giờ).
VN_TZ: Final = timezone(timedelta(hours=7), name="Asia/Ho_Chi_Minh")

_SAMPLE_SUFFIX: Final = " Dữ liệu mẫu."
_MAP_NOTE: Final = (
    "Số người báo cáo khác nhau (ước tính theo thiết bị) mà hệ thống ghi nhận lượt báo cáo "
    f"trong kỳ đã chọn. Mỗi tỉnh/thành chỉ hiện số khi có ít nhất {MIN_REPORTERS} người báo cáo "
    "khác nhau."
)
_HIDDEN_NOTE: Final = "Chưa đủ dữ liệu để công bố số lượng."
_VISIBLE_NOTE: Final = (
    "Số người báo cáo khác nhau (ước tính theo thiết bị) mà hệ thống ghi nhận lượt báo cáo "
    "trong kỳ đã chọn."
)


def map_note(*, is_sample: bool) -> str:
    return _MAP_NOTE + (_SAMPLE_SUFFIX if is_sample else "")


def region_note(*, hidden: bool, is_sample: bool) -> str:
    base = _HIDDEN_NOTE if hidden else _VISIBLE_NOTE
    return base + (_SAMPLE_SUFFIX if is_sample else "")


def vn_date(moment: datetime) -> date:
    """Ngày theo múi giờ Asia/Ho_Chi_Minh. Thời điểm không có múi giờ được coi là UTC."""
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=UTC)
    return moment.astimezone(VN_TZ).date()


def _visible_counts(aggregates: Iterable[RegionAggregate]) -> dict[str, int | None]:
    """Số người báo cáo khác nhau theo mã tỉnh/thành sau ngưỡng k ≥ 5 (dưới ngưỡng là None)."""
    counts = {agg.region_code: agg.reporter_count for agg in aggregates}
    return {str(code): value for code, value in apply_min_reporters(counts).items()}


def build_map_regions(
    aggregates: Sequence[RegionAggregate], regions: Sequence[Region] | None = None
) -> list[MapRegion]:
    """Đủ mọi tỉnh/thành theo thứ tự `regions.json`. Mã lạ trong `aggregates` bị bỏ qua."""
    visible = _visible_counts(aggregates)
    result: list[MapRegion] = []
    for region in regions if regions is not None else all_regions():
        count = visible.get(region.code)
        result.append(
            MapRegion(
                code=region.code,
                name=region.name,
                reporter_count=count,
                count_hidden=count is None,
            )
        )
    return result


def build_map_response(
    *,
    campaign_id: str,
    campaign_title: str,
    period: Period,
    aggregates: Sequence[RegionAggregate],
    is_sample: bool,
) -> MapResponse:
    return MapResponse(
        campaign_id=campaign_id,
        campaign_title=campaign_title,
        period=period,
        regions=build_map_regions(aggregates),
        is_sample=is_sample,
        note=map_note(is_sample=is_sample),
    )


def build_region_stats(
    *,
    region: Region,
    campaign_id: str,
    period: Period,
    aggregates: Sequence[RegionAggregate],
    is_sample: bool,
) -> RegionStats:
    """Thống kê một tỉnh/thành. Chỉ dùng hàng của đúng tỉnh/thành đó."""
    own = next((agg for agg in aggregates if agg.region_code == region.code), None)
    count = _visible_counts([own]).get(region.code) if own is not None else None
    # created_at là NOT NULL nên MAX không null khi có hàng. Thiếu thì coi như không đủ dữ liệu.
    if own is None or count is None or own.last_reported_at is None:
        return RegionStats(
            code=region.code,
            name=region.name,
            campaign_id=campaign_id,
            period=period,
            reporter_count=None,
            report_total=None,
            last_reported_on=None,
            count_hidden=True,
            is_sample=is_sample,
            note=region_note(hidden=True, is_sample=is_sample),
        )
    return RegionStats(
        code=region.code,
        name=region.name,
        campaign_id=campaign_id,
        period=period,
        reporter_count=count,
        report_total=own.report_total,
        last_reported_on=vn_date(own.last_reported_at),
        count_hidden=False,
        is_sample=is_sample,
        note=region_note(hidden=False, is_sample=is_sample),
    )
