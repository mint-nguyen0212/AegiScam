"""Tạo bản đồ ranh giới nhẹ cho 34 tỉnh/thành Việt Nam (địa giới từ 01/07/2025).

Đầu vào : data/sample/geo/Provinces.geojson (file lớn do chủ repo cung cấp, KHÔNG commit).
Đầu ra  : data/sample/geo/vn-provinces.geo.json (FeatureCollection 34 feature,
          properties chỉ gồm {code, name}), để frontend vẽ bằng SVG + d3-geo.

Các bước (xác định, cùng đầu vào và cùng tham số cho ra cùng kết quả):
1. Đọc file nguồn, xác định mã chuẩn 01..34 cho từng feature từ thuộc tính ``Ma``
   (``79`` cũ của TP. Hồ Chí Minh đổi thành ``29``), rồi đối chiếu diện tích tính từ
   hình học với bảng diện tích chính thức (OFFICIAL_AREAS_KM2). Lệch quá ngưỡng thì dừng.
   Mọi thuộc tính khác của nguồn (tên, ``Dtich_km2``, ``DanSo_ng``...) đều bị bỏ,
   vì nguồn có lỗi (ví dụ Ma 31 mang tên Lạng Sơn nhưng hình học là Đồng Tháp).
2. Bỏ các đảo nhỏ (dưới --min-island-km2), trừ quần đảo Hoàng Sa (Đà Nẵng) và
   Trường Sa (Khánh Hòa) được giữ lại.
3. Gọi ``mapshaper`` để làm sạch và đơn giản hóa theo topology (giữ đường biên chung).
4. Làm tròn tọa độ, loại đỉnh trùng và vòng suy biến, ghi JSON gọn.

Cách chạy (PowerShell, cần Node.js để ``npx`` tải mapshaper)::

    python -X utf8 eval/gen/build_vn_provinces_geojson.py
    python -X utf8 eval/gen/build_vn_provinces_geojson.py `
        --src data/sample/geo/Provinces.geojson `
        --out data/sample/geo/vn-provinces.geo.json `
        --simplify 4% --precision 0.001 --min-island-km2 5

Script chỉ dùng thư viện chuẩn của Python.
"""

from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SRC = REPO_ROOT / "data" / "sample" / "geo" / "Provinces.geojson"
DEFAULT_OUT = REPO_ROOT / "data" / "sample" / "geo" / "vn-provinces.geo.json"

EARTH_RADIUS_KM = 6371.0072  # bán kính cầu diện tích bằng nhau (authalic)

# Mã trong file nguồn khác mã chuẩn: 79 (mã cũ của TP.HCM) -> 29.
SOURCE_CODE_FIX: dict[str, str] = {"79": "29"}

# Mã chuẩn -> (tên chuẩn, diện tích chính thức km2). Tên khớp regions.json (HCM là mã 29).
# Diện tích theo các nghị quyết sắp xếp đơn vị hành chính cấp tỉnh 2025, làm tròn gần đúng.
OFFICIAL_AREAS_KM2: dict[str, tuple[str, float]] = {
    "01": ("Hà Nội", 3359.8),
    "02": ("Bắc Ninh", 4718.6),
    "03": ("Quảng Ninh", 6207.9),
    "04": ("Hải Phòng", 3194.7),
    "05": ("Hưng Yên", 2514.8),
    "06": ("Ninh Bình", 3942.6),
    "07": ("Cao Bằng", 6700.4),
    "08": ("Tuyên Quang", 13795.6),
    "09": ("Lào Cai", 13256.9),
    "10": ("Thái Nguyên", 8375.3),
    "11": ("Lạng Sơn", 8310.2),
    "12": ("Phú Thọ", 9361.4),
    "13": ("Điện Biên", 9539.9),
    "14": ("Lai Châu", 9068.8),
    "15": ("Sơn La", 14109.8),
    "16": ("Thanh Hóa", 11114.7),
    "17": ("Nghệ An", 16486.5),
    "18": ("Hà Tĩnh", 5994.4),
    "19": ("Quảng Trị", 12700.0),
    "20": ("Huế", 4947.1),
    "21": ("Đà Nẵng", 11859.6),
    "22": ("Quảng Ngãi", 14832.6),
    "23": ("Khánh Hòa", 8555.9),
    "24": ("Gia Lai", 21576.5),
    "25": ("Đắk Lắk", 18096.4),
    "26": ("Lâm Đồng", 24233.1),
    "27": ("Tây Ninh", 8536.4),
    "28": ("Đồng Nai", 12737.2),
    "29": ("TP. Hồ Chí Minh", 6772.6),
    "30": ("Vĩnh Long", 6296.2),
    "31": ("Đồng Tháp", 5938.7),
    "32": ("An Giang", 9888.9),
    "33": ("Cần Thơ", 6360.8),
    "34": ("Cà Mau", 7942.4),
}

# Quần đảo giữ lại: mã tỉnh -> kinh độ tối thiểu của đảo thuộc quần đảo đó.
# Hoàng Sa (Đà Nẵng) và Trường Sa (Khánh Hòa) đều nằm ở kinh độ >= 111 độ Đông;
# đảo ven bờ xa nhất của hai tỉnh (Lý Sơn, Hòn Khoai...) nằm ở kinh độ < 110.
ARCHIPELAGO_MIN_LON: dict[str, float] = {"21": 110.5, "23": 110.5}

# Ngưỡng lệch diện tích (so với chính thức) mà hình học nguồn phải đạt trước khi đơn giản hóa.
SOURCE_AREA_TOLERANCE = 0.06
# Ngưỡng lệch diện tích cho phép giữa bản đơn giản hóa và hình học nguồn.
SIMPLIFIED_AREA_TOLERANCE = 0.05

Ring = list[list[float]]
Polygon = list[Ring]


def _strip_accents(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", text.replace("Đ", "D").replace("đ", "d"))
    return "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")


def normalize_name(text: str) -> str:
    """Chuẩn hóa tên để so sánh: bỏ dấu, hạ chữ thường, bỏ ký tự không phải chữ/số."""
    base = _strip_accents(text).casefold()
    return "".join(ch for ch in base if ch.isalnum())


def ring_area_km2(ring: Ring) -> float:
    """Diện tích vòng (km2) bằng phép chiếu trụ diện tích bằng nhau Lambert trên mặt cầu."""
    total = 0.0
    for (lon1, lat1), (lon2, lat2) in zip(ring, ring[1:], strict=False):
        dx = math.radians(lon2 - lon1)
        total += dx * (math.sin(math.radians(lat1)) + math.sin(math.radians(lat2))) / 2
    return abs(total) * EARTH_RADIUS_KM**2


def polygon_area_km2(polygon: Polygon) -> float:
    outer = ring_area_km2(polygon[0])
    holes = sum(ring_area_km2(r) for r in polygon[1:])
    return max(outer - holes, 0.0)


def geometry_polygons(geometry: dict) -> list[Polygon]:
    if geometry["type"] == "Polygon":
        return [geometry["coordinates"]]
    if geometry["type"] == "MultiPolygon":
        return geometry["coordinates"]
    raise ValueError(f"Loại hình học không hỗ trợ: {geometry['type']}")


def polygons_area_km2(polygons: list[Polygon]) -> float:
    return sum(polygon_area_km2(p) for p in polygons)


def polygon_mean_lon(polygon: Polygon) -> float:
    ring = polygon[0]
    return sum(p[0] for p in ring) / len(ring)


def is_archipelago(code: str, polygon: Polygon) -> bool:
    """Polygon có thuộc quần đảo Hoàng Sa (Đà Nẵng) hoặc Trường Sa (Khánh Hòa) không."""
    min_lon = ARCHIPELAGO_MIN_LON.get(code)
    return min_lon is not None and polygon_mean_lon(polygon) >= min_lon


def land_area_km2(code: str, polygons: list[Polygon]) -> float:
    """Diện tích phần đất liền và đảo gần bờ, không tính quần đảo.

    Polygon quần đảo trong nguồn là phạm vi rạn san hô/đảo (hàng nghìn km2 cộng lại),
    không phải diện tích đất, nên không dùng để đối chiếu với diện tích chính thức.
    """
    return sum(polygon_area_km2(p) for p in polygons if not is_archipelago(code, p))


def assign_codes(features: list[dict]) -> tuple[dict[str, list[Polygon]], list[str]]:
    """Gán mã chuẩn cho từng feature nguồn. Dừng (SystemExit) nếu có điểm không chắc chắn."""
    assigned: dict[str, list[Polygon]] = {}
    notes: list[str] = []
    for feature in features:
        props = feature.get("properties") or {}
        raw_code = str(props.get("Ma", "")).strip()
        code = SOURCE_CODE_FIX.get(raw_code, raw_code)
        if code not in OFFICIAL_AREAS_KM2:
            raise SystemExit(f"DỪNG: mã nguồn không xác định được: Ma={raw_code!r}")
        if code in assigned:
            raise SystemExit(f"DỪNG: mã {code} xuất hiện hơn một lần trong nguồn")
        name, official = OFFICIAL_AREAS_KM2[code]
        polygons = geometry_polygons(feature["geometry"])
        area = land_area_km2(code, polygons)
        deviation = (area - official) / official
        if abs(deviation) > SOURCE_AREA_TOLERANCE:
            raise SystemExit(
                f"DỪNG: feature Ma={raw_code} ({props.get('TinhThanh')!r}) gán mã {code} "
                f"({name}) nhưng diện tích hình học {area:.0f} km2 lệch {deviation:+.1%} "
                f"so với chính thức {official:.0f} km2"
            )
        if raw_code != code:
            notes.append(f"Ma {raw_code} -> {code} ({name})")
        src_name = str(props.get("TinhThanh", ""))
        if normalize_name(src_name) != normalize_name(name):
            notes.append(
                f"Thuộc tính tên của Ma {raw_code} là {src_name!r} nhưng hình học khớp "
                f"{name} (mã {code}, lệch diện tích {deviation:+.1%}); dùng tên chuẩn"
            )
        assigned[code] = polygons
    missing = sorted(set(OFFICIAL_AREAS_KM2) - set(assigned))
    if missing:
        raise SystemExit(f"DỪNG: thiếu mã trong nguồn: {missing}")
    return assigned, notes


def filter_islands(
    assigned: dict[str, list[Polygon]], min_island_km2: float
) -> dict[str, list[Polygon]]:
    """Bỏ đảo nhỏ, giữ quần đảo Hoàng Sa và Trường Sa và polygon lớn nhất của mỗi tỉnh."""
    kept: dict[str, list[Polygon]] = {}
    for code, polygons in assigned.items():
        areas = [polygon_area_km2(p) for p in polygons]
        biggest = max(range(len(polygons)), key=lambda i: areas[i])
        selected: list[Polygon] = []
        for i, polygon in enumerate(polygons):
            if i == biggest or areas[i] >= min_island_km2 or is_archipelago(code, polygon):
                selected.append(polygon)
        kept[code] = selected
    return kept


def write_temp_geojson(kept: dict[str, list[Polygon]], path: Path) -> None:
    features = [
        {
            "type": "Feature",
            "properties": {"code": code, "name": OFFICIAL_AREAS_KM2[code][0]},
            "geometry": {"type": "MultiPolygon", "coordinates": kept[code]},
        }
        for code in sorted(kept)
    ]
    path.write_text(
        json.dumps({"type": "FeatureCollection", "features": features}, ensure_ascii=False),
        encoding="utf-8",
    )


def run_mapshaper(src: Path, dst: Path, simplify: str, precision: float) -> None:
    npx = shutil.which("npx")
    if npx is None:
        raise SystemExit("DỪNG: không tìm thấy npx. Cần cài Node.js để chạy mapshaper.")
    cmd = [
        npx,
        "--yes",
        "mapshaper",
        str(src),
        "-snap",
        "-clean",
        "-simplify",
        "visvalingam",
        simplify,
        "keep-shapes",
        "-clean",
        "-o",
        str(dst),
        "format=geojson",
        f"precision={precision}",
    ]
    print("Chạy:", " ".join(cmd))
    subprocess.run(cmd, check=True)


def clean_ring(ring: Ring, decimals: int) -> Ring | None:
    """Làm tròn, bỏ đỉnh trùng liên tiếp, đóng vòng. Trả None nếu vòng suy biến."""
    points: Ring = []
    for lon, lat in ring:
        point = [round(lon, decimals), round(lat, decimals)]
        if not points or points[-1] != point:
            points.append(point)
    if points and points[0] != points[-1]:
        points.append(list(points[0]))
    if len(points) < 4 or ring_area_km2(points) <= 0.0:
        return None
    return points


def clean_geometry(geometry: dict, decimals: int) -> dict:
    polygons: list[Polygon] = []
    for polygon in geometry_polygons(geometry):
        outer = clean_ring(polygon[0], decimals)
        if outer is None:
            continue
        holes = [r for r in (clean_ring(h, decimals) for h in polygon[1:]) if r is not None]
        polygons.append([outer, *holes])
    if not polygons:
        raise SystemExit("DỪNG: một tỉnh mất toàn bộ hình học sau khi đơn giản hóa")
    return {"type": "MultiPolygon", "coordinates": polygons}


def format_json(features: list[dict]) -> str:
    """JSON gọn, mỗi feature một dòng để diff dễ đọc."""

    def dump(value: object) -> str:
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))

    lines = ",\n".join(dump(f) for f in features)
    return f'{{"type":"FeatureCollection","features":[\n{lines}\n]}}\n'


def count_vertices(polygons: list[Polygon]) -> int:
    return sum(len(ring) for polygon in polygons for ring in polygon)


def build(args: argparse.Namespace) -> int:
    src: Path = args.src
    out: Path = args.out
    if not src.exists():
        raise SystemExit(f"DỪNG: không thấy file nguồn {src}")

    source = json.loads(src.read_text(encoding="utf-8"))
    features = source["features"]
    print(f"Nguồn: {src.name}, {src.stat().st_size:,} byte, {len(features)} feature")
    if len(features) != 34:
        raise SystemExit(f"DỪNG: nguồn có {len(features)} feature, cần đúng 34")

    assigned, notes = assign_codes(features)
    print("Ghi chú ánh xạ:")
    for note in notes:
        print("  -", note)
    source_areas = {code: land_area_km2(code, p) for code, p in assigned.items()}
    source_polys = {code: len(p) for code, p in assigned.items()}
    source_vertices = sum(count_vertices(p) for p in assigned.values())

    kept = filter_islands(assigned, args.min_island_km2)

    with tempfile.TemporaryDirectory(prefix="vn-provinces-") as tmp:
        tmp_in = Path(tmp) / "in.geojson"
        tmp_out = Path(tmp) / "out.geojson"
        write_temp_geojson(kept, tmp_in)
        run_mapshaper(tmp_in, tmp_out, args.simplify, args.precision)
        simplified = json.loads(tmp_out.read_text(encoding="utf-8"))

    decimals = max(0, round(-math.log10(args.precision)))
    by_code: dict[str, dict] = {}
    for feature in simplified["features"]:
        code = str(feature["properties"]["code"])
        by_code[code] = clean_geometry(feature["geometry"], decimals)
    missing = sorted(set(OFFICIAL_AREAS_KM2) - set(by_code))
    if missing:
        raise SystemExit(f"DỪNG: mất tỉnh sau khi đơn giản hóa: {missing}")

    out_features = [
        {
            "type": "Feature",
            "properties": {"code": code, "name": OFFICIAL_AREAS_KM2[code][0]},
            "geometry": by_code[code],
        }
        for code in sorted(by_code)
    ]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(format_json(out_features), encoding="utf-8", newline="\n")

    print(f"\nĐã ghi {out} ({out.stat().st_size:,} byte)")
    print(f"Đỉnh nguồn: {source_vertices:,}")
    print(
        "| Mã | Tỉnh/thành | Tính từ nguồn (km2) | Chính thức (km2) | Lệch % | "
        "Sau đơn giản hóa (km2) | Lệch so với nguồn % | Polygon (nguồn -> sau) |"
    )
    print("|---|---|---:|---:|---:|---:|---:|---:|")
    worst = 0.0
    for feature in out_features:
        code = feature["properties"]["code"]
        name, official = OFFICIAL_AREAS_KM2[code]
        after_polys = feature["geometry"]["coordinates"]
        after = land_area_km2(code, after_polys)
        dev_official = (source_areas[code] - official) / official * 100
        dev_simplified = (after - source_areas[code]) / source_areas[code] * 100
        worst = max(worst, abs(dev_simplified))
        print(
            f"| {code} | {name} | {source_areas[code]:,.0f} | {official:,.0f} | "
            f"{dev_official:+.1f} | {after:,.0f} | {dev_simplified:+.1f} | "
            f"{source_polys[code]} -> {len(after_polys)} |"
        )
    total_after = sum(count_vertices(f["geometry"]["coordinates"]) for f in out_features)
    print(f"\nĐỉnh sau: {total_after:,}; lệch diện tích lớn nhất so với nguồn: {worst:.2f}%")
    if worst > SIMPLIFIED_AREA_TOLERANCE * 100:
        print("CẢNH BÁO: lệch diện tích sau đơn giản hóa vượt ngưỡng", file=sys.stderr)
        return 1
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--src", type=Path, default=DEFAULT_SRC, help="GeoJSON nguồn")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="GeoJSON đầu ra")
    parser.add_argument("--simplify", default="4%", help="mức giữ đỉnh của mapshaper, ví dụ 3%%")
    parser.add_argument(
        "--precision", type=float, default=0.001, help="độ chính xác tọa độ (độ), ví dụ 0.001"
    )
    parser.add_argument(
        "--min-island-km2",
        type=float,
        default=5.0,
        help="đảo nhỏ hơn ngưỡng này bị bỏ (trừ Hoàng Sa, Trường Sa)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    return build(parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
