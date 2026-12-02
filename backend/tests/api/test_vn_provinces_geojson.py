"""Kiểm tra dữ liệu ranh giới 34 tỉnh/thành (data/sample/geo/vn-provinces.geo.json).

Test chỉ đọc file đã commit, không phụ thuộc vào Provinces.geojson (file nguồn không có trong CI).
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

GEO_DIR = Path(__file__).resolve().parents[3] / "data" / "sample" / "geo"
GEOJSON_PATH = GEO_DIR / "vn-provinces.geo.json"
REGIONS_PATH = GEO_DIR / "regions.json"

MAX_BYTES = 300 * 1024
VALID_CODES = {f"{n:02d}" for n in range(1, 35)}
HCM_NAME = "TP. Hồ Chí Minh"
HCM_CODE = "29"
HCM_LEGACY_CODE = "79"  # regions.json cũ trên dev ghi 79; bản mới ghi 29
OFFSHORE_MIN_LON = 110.5  # Hoàng Sa và Trường Sa nằm ở kinh độ >= 111


@pytest.fixture(scope="module")
def collection() -> dict:
    return json.loads(GEOJSON_PATH.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def features(collection: dict) -> list[dict]:
    return collection["features"]


@pytest.fixture(scope="module")
def regions() -> list[dict]:
    return json.loads(REGIONS_PATH.read_text(encoding="utf-8"))["regions"]


def _polygons(feature: dict) -> list[list[list[list[float]]]]:
    geometry = feature["geometry"]
    if geometry["type"] == "Polygon":
        return [geometry["coordinates"]]
    assert geometry["type"] == "MultiPolygon"
    return geometry["coordinates"]


def _all_points(features: list[dict]) -> list[list[float]]:
    return [
        point
        for feature in features
        for polygon in _polygons(feature)
        for ring in polygon
        for point in ring
    ]


def _by_name(features: list[dict], name: str) -> dict:
    matches = [f for f in features if f["properties"]["name"] == name]
    assert len(matches) == 1, f"Phải có đúng một feature tên {name!r}"
    return matches[0]


def test_file_size_under_limit() -> None:
    assert GEOJSON_PATH.stat().st_size < MAX_BYTES


def test_is_feature_collection_with_34_features(collection: dict, features: list[dict]) -> None:
    assert collection["type"] == "FeatureCollection"
    assert len(features) == 34
    assert all(f["type"] == "Feature" for f in features)


def test_codes_unique_and_cover_01_to_34(features: list[dict]) -> None:
    codes = [f["properties"]["code"] for f in features]
    assert len(set(codes)) == 34
    assert set(codes) == VALID_CODES


def test_properties_only_code_and_name(features: list[dict]) -> None:
    for feature in features:
        assert set(feature["properties"]) == {"code", "name"}
        assert isinstance(feature["properties"]["code"], str)
        assert len(feature["properties"]["code"]) == 2
        assert feature["properties"]["name"].strip()


def test_names_match_regions_json(features: list[dict], regions: list[dict]) -> None:
    """So khớp theo tên; chịu được cả regions.json cũ (HCM = 79) và mới (HCM = 29)."""
    geo_by_name = {f["properties"]["name"]: f["properties"]["code"] for f in features}
    region_names = {r["name"] for r in regions}
    assert set(geo_by_name) == region_names
    assert len(regions) == 34
    for region in regions:
        geo_code = geo_by_name[region["name"]]
        assert geo_code in VALID_CODES
        if region["name"] == HCM_NAME and region["code"] == HCM_LEGACY_CODE:
            assert geo_code == HCM_CODE
        else:
            assert geo_code == region["code"]


def test_hcm_uses_code_29(features: list[dict]) -> None:
    assert _by_name(features, HCM_NAME)["properties"]["code"] == HCM_CODE


def test_geometry_types(features: list[dict]) -> None:
    for feature in features:
        assert feature["geometry"]["type"] in {"Polygon", "MultiPolygon"}
        assert _polygons(feature), feature["properties"]


def test_rings_closed_and_non_degenerate(features: list[dict]) -> None:
    for feature in features:
        for polygon in _polygons(feature):
            assert polygon, feature["properties"]
            for ring in polygon:
                assert len(ring) >= 4
                assert ring[0] == ring[-1]
                assert len({tuple(p) for p in ring}) >= 3


def test_coordinates_finite_and_in_range(features: list[dict]) -> None:
    points = _all_points(features)
    assert points
    for point in points:
        assert len(point) == 2
        lon, lat = point
        assert math.isfinite(lon)
        assert math.isfinite(lat)
        assert -180 <= lon <= 180
        assert -90 <= lat <= 90


def test_overall_bbox_is_around_vietnam(features: list[dict]) -> None:
    points = _all_points(features)
    lons = [p[0] for p in points]
    lats = [p[1] for p in points]
    assert 102 <= min(lons) and max(lons) <= 118
    assert 6 <= min(lats) and max(lats) <= 24


@pytest.mark.parametrize("name", ["Đà Nẵng", "Khánh Hòa"])
def test_archipelago_provinces_keep_islands(features: list[dict], name: str) -> None:
    polygons = _polygons(_by_name(features, name))
    assert len(polygons) > 1
    offshore = [p for p in polygons if min(pt[0] for pt in p[0]) >= OFFSHORE_MIN_LON]
    assert offshore, f"{name} phải còn đảo ngoài khơi (Hoàng Sa hoặc Trường Sa)"


def test_small_provinces_are_not_lost(features: list[dict]) -> None:
    for name in ["Hà Nội", "Bắc Ninh", "Hưng Yên", "Huế"]:
        polygons = _polygons(_by_name(features, name))
        assert sum(len(p[0]) for p in polygons) >= 20
