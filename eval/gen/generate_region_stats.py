"""Sinh thống kê khu vực giả lập cho B-12: data/sample/outbreaks/region_stats.sample.json.

Đầu vào là data/sample/geo/regions.json (D8): đối tượng `{"version": ..., "regions": [{"code": ..., "name": ...,
...}]}`. Script cũng nhận một mảng `[{"code": ..., "name": ...}]` thuần (dùng cho test). Script không tự
tạo danh sách mã.

Đầu ra là mảng `RegionStats` theo docs/contracts/platform.md. Khu vực có ít hơn K_MIN_REPORTERS
người báo cáo khác nhau bị ẩn: `report_count = null` và `count_hidden = true`.

Ghi chú:
- Ngưỡng k được khai báo cục bộ tại đây để script chạy độc lập. Khi B-11 merge, thay bằng
  `apply_min_reporters` trong backend/app/ai/privacy/thresholds.py.
- Schema `RegionStats` không có trường `is_sample`. Mọi dòng mang ghi chú bắt đầu bằng
  "Dữ liệu mẫu" để đánh dấu. Việc thêm `is_sample` cần PR contract (xem báo cáo B-12).
"""

from __future__ import annotations

import argparse
import json
import logging
import random
from pathlib import Path
from typing import Any, Final

K_MIN_REPORTERS: Final = 5
PERIODS: Final = ("7d", "30d", "90d", "all")
SAMPLE_NOTE: Final = "Dữ liệu mẫu. Số liệu tổng hợp giả lập, không chứa thông tin cá nhân."
DEFAULT_SEED: Final = 1
LOW_COUNT_SHARE: Final = 0.15

REPO_ROOT: Final = Path(__file__).resolve().parents[2]
DEFAULT_OUT: Final = REPO_ROOT / "data" / "sample" / "outbreaks" / "region_stats.sample.json"

logger = logging.getLogger(__name__)


def load_regions(path: Path) -> list[dict[str, str]]:
    """Đọc và kiểm tra danh sách khu vực. Mã phải duy nhất."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict):
        data = data.get("regions")
    if not isinstance(data, list) or not data:
        raise ValueError(f"{path}: cần một mảng khu vực không rỗng")
    regions: list[dict[str, str]] = []
    seen: set[str] = set()
    for item in data:
        if (
            not isinstance(item, dict)
            or not isinstance(item.get("code"), str)
            or not isinstance(item.get("name"), str)
        ):
            raise ValueError(f"{path}: mục khu vực không hợp lệ: {item!r}")
        code = item["code"]
        if code in seen:
            raise ValueError(f"{path}: trùng mã khu vực {code!r}")
        seen.add(code)
        regions.append({"code": code, "name": item["name"]})
    return regions


def synthetic_distinct_reporters(regions: list[dict[str, str]], *, seed: int) -> dict[str, int]:
    """Sinh số người báo cáo khác nhau giả lập, có một phần ô cố ý dưới ngưỡng để kiểm thử ẩn."""
    rng = random.Random(seed)
    counts: dict[str, int] = {}
    for region in regions:
        if rng.random() < LOW_COUNT_SHARE:
            counts[region["code"]] = rng.randint(0, K_MIN_REPORTERS - 1)
        else:
            counts[region["code"]] = rng.randint(K_MIN_REPORTERS, 60)
    return counts


def to_region_stats(
    regions: list[dict[str, str]],
    distinct_reporters: dict[str, int],
    *,
    period: str,
    k: int = K_MIN_REPORTERS,
) -> list[dict[str, Any]]:
    """Chuyển số đếm thành các dòng RegionStats, ẩn số liệu dưới ngưỡng k."""
    if period not in PERIODS:
        raise ValueError(f"period không hợp lệ: {period!r}")
    rows: list[dict[str, Any]] = []
    for region in regions:
        code = region["code"]
        if code not in distinct_reporters:
            raise ValueError(f"thiếu số liệu cho khu vực {code!r}")
        count = distinct_reporters[code]
        if count < 0:
            raise ValueError(f"số người báo cáo không được âm: {code!r}")
        hidden = count < k
        rows.append(
            {
                "code": code,
                "name": region["name"],
                "period": period,
                "report_count": None if hidden else count,
                "count_hidden": hidden,
                "note": SAMPLE_NOTE,
            }
        )
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Sinh region_stats.sample.json (dữ liệu giả lập).")
    parser.add_argument(
        "--regions",
        type=Path,
        required=True,
        help="File regions.json (data/sample/geo/regions.json).",
    )
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--period", choices=PERIODS, default="30d")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = parser.parse_args(argv)

    regions = load_regions(args.regions)
    counts = synthetic_distinct_reporters(regions, seed=args.seed)
    rows = to_region_stats(regions, counts, period=args.period)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    logger.info("Đã ghi %d dòng vào %s", len(rows), args.out)
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    raise SystemExit(main())
