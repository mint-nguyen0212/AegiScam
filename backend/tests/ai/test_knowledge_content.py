"""Kiểm tra nội dung kiến thức và thống kê khu vực giả lập (B-12).

- Bài kiến thức: frontmatter hợp lệ theo `KnowledgeTopic`, slug duy nhất, đủ mục bắt buộc,
  chỉ dùng dữ liệu giả lập (số điện thoại 0900000xxx, tài khoản 9999xxxxxxxx, domain .example).
- Thống kê khu vực: chỉ kiểm tra khi đã có data/sample/geo/regions.json (D8). Khi thiếu,
  các test này bị bỏ qua vì phần đó đang bị chặn.
- Script `eval/gen/generate_region_stats.py`: kiểm tra bằng danh sách mã giả trong fixture,
  không phải danh sách tỉnh/thành thật.
"""

from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from pydantic import BaseModel, ConfigDict, model_validator

from app.schemas.ai_enums import ScenarioFamily
from app.schemas.knowledge import KnowledgeTopic

REPO_ROOT = Path(__file__).resolve().parents[3]
KNOWLEDGE_DIR = REPO_ROOT / "data" / "sample" / "knowledge"
OUTBREAKS_DIR = REPO_ROOT / "data" / "sample" / "outbreaks"
REGIONS_FILE = REPO_ROOT / "data" / "sample" / "geo" / "regions.json"
REGION_STATS_FILE = OUTBREAKS_DIR / "region_stats.sample.json"
GENERATOR_FILE = REPO_ROOT / "eval" / "gen" / "generate_region_stats.py"

EXPECTED_TOPICS: dict[str, ScenarioFamily] = {
    "tuyen-dung-gia": ScenarioFamily.FAKE_RECRUITMENT,
    "mao-danh-ngan-hang-co-quan": ScenarioFamily.BANK_OR_AUTHORITY_IMPERSONATION,
    "dau-tu": ScenarioFamily.INVESTMENT_SCAM,
    "vay-ung-tien": ScenarioFamily.LOAN_SCAM,
    "phi-truoc": ScenarioFamily.ADVANCE_FEE,
    "phishing": ScenarioFamily.PHISHING_LINK,
}
REQUIRED_SECTIONS = ("## Dấu hiệu nhận biết", "## Cách xác minh", "## Nếu bạn đã")
KNOWN_ROUTES = ("/phan-tich", "/tra-cuu", "/o-dich")

PHONE_CANDIDATE = re.compile(r"(?<!\d)0\d{9,10}(?!\d)")
SAMPLE_PHONE = re.compile(r"^0900000\d{3}$")
BANK_ACCOUNT_CANDIDATE = re.compile(r"(?<!\d)\d{12}(?!\d)")
URL_HOST = re.compile(r"https?://([^/\s)]+)")
INTERNAL_LINK = re.compile(r"\]\((/[^)\s]*)\)")


class LegacyRegionStats(BaseModel):
    """Hình dạng hàng của region_stats.sample.json (tổng hợp toàn hệ thống, chưa theo chiến dịch).

    Tạm giữ ở đây để test bộ sinh cũ chạy được sau khi `RegionStats` công khai đổi sang số theo
    chiến dịch (D12). T-13D thay bộ sinh này và xóa lớp này cùng `region_stats.sample.json`.
    """

    model_config = ConfigDict(extra="forbid")

    code: str
    name: str
    period: str
    report_count: int | None
    count_hidden: bool
    note: str

    @model_validator(mode="after")
    def _hidden_iff_null(self) -> LegacyRegionStats:
        assert (self.report_count is None) == self.count_hidden
        return self


def parse_topic_file(path: Path) -> tuple[dict[str, Any], str]:
    """Tách frontmatter kiểu `key: value` (một dòng mỗi khóa) và phần thân bài."""
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    lines = text.split("\n")
    if lines[0].strip() != "---":
        raise ValueError(f"{path.name}: thiếu dòng mở frontmatter '---'")
    try:
        end = lines.index("---", 1)
    except ValueError as exc:
        raise ValueError(f"{path.name}: thiếu dòng đóng frontmatter '---'") from exc

    meta: dict[str, Any] = {}
    for raw in lines[1:end]:
        if not raw.strip():
            continue
        key, sep, value = raw.partition(":")
        if not sep or not re.fullmatch(r"[a-z_]+", key):
            raise ValueError(f"{path.name}: dòng frontmatter không hợp lệ: {raw!r}")
        if key in meta:
            raise ValueError(f"{path.name}: khóa frontmatter bị trùng: {key}")
        value = value.strip()
        if value in ("true", "false"):
            meta[key] = value == "true"
        else:
            meta[key] = value
    body = "\n".join(lines[end + 1 :]).strip()
    return meta, body


def _topic_files() -> list[Path]:
    return sorted(KNOWLEDGE_DIR.glob("*.md"))


def test_knowledge_covers_the_six_expected_topics() -> None:
    assert {p.stem for p in _topic_files()} == set(EXPECTED_TOPICS)


@pytest.mark.parametrize("path", _topic_files(), ids=lambda p: p.stem)
def test_topic_frontmatter_matches_schema(path: Path) -> None:
    meta, body = parse_topic_file(path)
    topic = KnowledgeTopic(**meta, body_markdown=body)

    assert topic.slug == path.stem
    assert topic.scenario_family is EXPECTED_TOPICS[path.stem]
    assert topic.is_sample is True
    lines = body.splitlines()
    for section in REQUIRED_SECTIONS:
        assert any(line.startswith(section) for line in lines), f"{path.name}: thiếu {section}"


def test_topic_slugs_are_unique() -> None:
    slugs = [parse_topic_file(p)[0]["slug"] for p in _topic_files()]
    assert len(slugs) == len(set(slugs))


@pytest.mark.parametrize("path", _topic_files(), ids=lambda p: p.stem)
def test_topic_body_uses_only_synthetic_contacts(path: Path) -> None:
    _, body = parse_topic_file(path)
    for match in PHONE_CANDIDATE.finditer(body):
        assert SAMPLE_PHONE.match(match.group()), f"{path.name}: SĐT không phải dữ liệu mẫu"
    for match in BANK_ACCOUNT_CANDIDATE.finditer(body):
        assert match.group().startswith("9999"), f"{path.name}: STK không phải dữ liệu mẫu"
    for match in URL_HOST.finditer(body):
        assert match.group(1).endswith(".example"), f"{path.name}: domain không phải .example"


@pytest.mark.parametrize("path", _topic_files(), ids=lambda p: p.stem)
def test_topic_internal_links_point_to_known_routes(path: Path) -> None:
    _, body = parse_topic_file(path)
    for link in INTERNAL_LINK.findall(body):
        assert any(link == r or link.startswith(r + "/") for r in KNOWN_ROUTES), (
            f"{path.name}: liên kết nội bộ không tồn tại: {link}"
        )


@pytest.mark.skipif(
    not REGIONS_FILE.exists(),
    reason="Bị chặn: chưa có data/sample/geo/regions.json (T-13, D8), chưa sinh region_stats",
)
def test_region_stats_sample_matches_contract() -> None:
    assert REGION_STATS_FILE.exists(), "regions.json đã có nhưng chưa sinh region_stats.sample.json"
    rows = json.loads(REGION_STATS_FILE.read_text(encoding="utf-8"))
    assert isinstance(rows, list) and rows
    stats = [LegacyRegionStats.model_validate(row) for row in rows]

    assert all("Dữ liệu mẫu" in s.note for s in stats)
    assert any(s.count_hidden for s in stats), "cần ít nhất một ô dưới ngưỡng k=5"
    assert any(not s.count_hidden for s in stats)
    codes = [s.code for s in stats]
    assert len(codes) == len(set(codes))

    regions = json.loads(REGIONS_FILE.read_text(encoding="utf-8"))["regions"]
    assert set(codes) == {r["code"] for r in regions}


def _load_generator() -> ModuleType:
    spec = importlib.util.spec_from_file_location("generate_region_stats", GENERATOR_FILE)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


gen = _load_generator()

# Mã giả chỉ dùng trong test. Đây không phải danh sách tỉnh/thành thật.
FIXTURE_REGIONS = [
    {"code": "TEST-A", "name": "Khu vực thử A"},
    {"code": "TEST-B", "name": "Khu vực thử B"},
    {"code": "TEST-C", "name": "Khu vực thử C"},
    {"code": "TEST-D", "name": "Khu vực thử D"},
]


def test_generator_hides_counts_below_threshold() -> None:
    counts = {"TEST-A": 4, "TEST-B": 5, "TEST-C": 0, "TEST-D": 60}
    rows = gen.to_region_stats(FIXTURE_REGIONS, counts, period="30d")
    stats = {row["code"]: LegacyRegionStats.model_validate(row) for row in rows}

    assert stats["TEST-A"].report_count is None and stats["TEST-A"].count_hidden
    assert stats["TEST-B"].report_count == 5 and not stats["TEST-B"].count_hidden
    assert stats["TEST-C"].report_count is None and stats["TEST-C"].count_hidden
    assert stats["TEST-D"].report_count == 60 and not stats["TEST-D"].count_hidden


def test_generator_rejects_missing_count_and_bad_period() -> None:
    with pytest.raises(ValueError, match="thiếu số liệu"):
        gen.to_region_stats(FIXTURE_REGIONS, {"TEST-A": 9}, period="30d")
    full = {r["code"]: 9 for r in FIXTURE_REGIONS}
    with pytest.raises(ValueError, match="period"):
        gen.to_region_stats(FIXTURE_REGIONS, full, period="365d")


def test_load_regions_rejects_duplicate_codes(tmp_path: Path) -> None:
    path = tmp_path / "regions.json"
    path.write_text(
        json.dumps([{"code": "TEST-A", "name": "x"}, {"code": "TEST-A", "name": "y"}]),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="trùng mã"):
        gen.load_regions(path)


def test_load_regions_reads_object_with_regions_key(tmp_path: Path) -> None:
    path = tmp_path / "regions.json"
    doc = {
        "version": "1.0",
        "regions": [{"code": "01", "name": "A", "type": "city", "aliases": []}],
    }
    path.write_text(json.dumps(doc), encoding="utf-8")
    assert gen.load_regions(path) == [{"code": "01", "name": "A"}]


def test_main_writes_valid_deterministic_file(tmp_path: Path) -> None:
    regions = [{"code": f"TEST-{i:02d}", "name": f"Khu vực thử {i}"} for i in range(40)]
    regions_path = tmp_path / "regions.json"
    regions_path.write_text(json.dumps(regions, ensure_ascii=False), encoding="utf-8")
    out_a = tmp_path / "a.json"
    out_b = tmp_path / "b.json"

    assert gen.main(["--regions", str(regions_path), "--out", str(out_a)]) == 0
    assert gen.main(["--regions", str(regions_path), "--out", str(out_b)]) == 0

    assert out_a.read_bytes() == out_b.read_bytes()
    rows = json.loads(out_a.read_text(encoding="utf-8"))
    stats = [LegacyRegionStats.model_validate(row) for row in rows]
    assert len(stats) == 40
    assert all("Dữ liệu mẫu" in s.note for s in stats)
    assert any(s.count_hidden for s in stats)
    assert any(not s.count_hidden for s in stats)
