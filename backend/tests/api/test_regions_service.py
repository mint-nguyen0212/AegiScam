"""services/regions.py: nạp 34 tỉnh/thành từ data/sample/geo/regions.json."""

from app.services.regions import all_regions, get_region, is_valid_region_code, region_name


def test_loads_34_regions_in_file_order() -> None:
    regions = all_regions()
    assert len(regions) == 34
    assert [region.code for region in regions] == [f"{n:02d}" for n in range(1, 35)]


def test_regions_are_cached() -> None:
    assert all_regions() is all_regions()


def test_lookup_by_code() -> None:
    assert region_name("29") == "TP. Hồ Chí Minh"
    assert region_name("01") == "Hà Nội"
    region = get_region("29")
    assert region is not None and region.code == "29"


def test_unknown_codes_are_invalid() -> None:
    for code in ("00", "35", "1", "029", "", "ha-noi", "29 "):
        assert get_region(code) is None
        assert region_name(code) is None
        assert is_valid_region_code(code) is False
    assert is_valid_region_code("34") is True
