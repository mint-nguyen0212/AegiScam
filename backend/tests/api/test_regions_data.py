"""Kiểm tra dữ liệu `data/sample/geo/regions.json` (danh sách tỉnh/thành hợp lệ, D8)."""

import json
from pathlib import Path

from app.ai.privacy.contribution import validate_region_code

REGIONS_PATH = Path(__file__).resolve().parents[3] / "data" / "sample" / "geo" / "regions.json"


def _load() -> dict:
    return json.loads(REGIONS_PATH.read_text(encoding="utf-8"))


def test_regions_file_has_version_and_34_regions() -> None:
    doc = _load()
    assert doc["version"] == "1.0"
    assert len(doc["regions"]) == 34


def test_region_codes_and_names_are_unique() -> None:
    regions = _load()["regions"]
    codes = [r["code"] for r in regions]
    names = [r["name"] for r in regions]
    assert len(set(codes)) == len(codes)
    assert len(set(names)) == len(names)


def test_region_fields_have_expected_shape() -> None:
    for region in _load()["regions"]:
        assert set(region) == {"code", "name", "type", "aliases"}
        assert region["type"] in {"province", "city"}
        assert region["name"].strip() == region["name"] and region["name"]
        assert all(isinstance(alias, str) and alias for alias in region["aliases"])


def test_every_region_code_passes_contribution_validation() -> None:
    for region in _load()["regions"]:
        assert validate_region_code(region["code"]) == region["code"]


def test_alias_is_never_the_name_of_another_region() -> None:
    regions = _load()["regions"]
    names = {r["name"] for r in regions}
    for region in regions:
        assert not names.intersection(region["aliases"]), region["code"]
