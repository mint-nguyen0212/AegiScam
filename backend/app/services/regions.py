"""Danh sách 34 tỉnh/thành cho bản đồ Ổ dịch (T-13, D8, D12).

Nạp `data/sample/geo/regions.json` một lần và giữ trong bộ nhớ. Đường dẫn tính từ gốc repo,
không phụ thuộc thư mục chạy lệnh. Mã hợp lệ là chuỗi hai chữ số "01".."34"; thứ tự giữ đúng như
trong file.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Final

# backend/app/services/regions.py -> gốc repo.
REPO_ROOT: Final = Path(__file__).resolve().parents[3]
REGIONS_FILE: Final = REPO_ROOT / "data" / "sample" / "geo" / "regions.json"


class RegionDataError(Exception):
    """File tỉnh/thành thiếu hoặc sai định dạng."""


@dataclass(frozen=True)
class Region:
    code: str
    name: str


@lru_cache(maxsize=1)
def all_regions() -> tuple[Region, ...]:
    """Toàn bộ tỉnh/thành theo thứ tự trong `regions.json`."""
    try:
        raw = json.loads(REGIONS_FILE.read_text(encoding="utf-8"))
        regions = tuple(Region(code=str(r["code"]), name=str(r["name"])) for r in raw["regions"])
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise RegionDataError(f"Không đọc được {REGIONS_FILE.name}") from exc
    if not regions or len({region.code for region in regions}) != len(regions):
        raise RegionDataError(f"{REGIONS_FILE.name}: danh sách rỗng hoặc có mã trùng")
    return regions


@lru_cache(maxsize=1)
def _by_code() -> dict[str, Region]:
    return {region.code: region for region in all_regions()}


def get_region(code: str) -> Region | None:
    """Trả tỉnh/thành theo mã, hoặc None nếu mã không hợp lệ."""
    return _by_code().get(code)


def is_valid_region_code(code: str) -> bool:
    return code in _by_code()


def region_name(code: str) -> str | None:
    region = get_region(code)
    return region.name if region else None
