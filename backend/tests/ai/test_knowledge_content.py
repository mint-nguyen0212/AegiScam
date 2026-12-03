"""Kiểm tra nội dung kiến thức giả lập (B-12).

- Bài kiến thức: frontmatter hợp lệ theo `KnowledgeTopic`, slug duy nhất, đủ mục bắt buộc,
  chỉ dùng dữ liệu giả lập (số điện thoại 0900000xxx, tài khoản 9999xxxxxxxx, domain .example).
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest

from app.schemas.ai_enums import ScenarioFamily
from app.schemas.knowledge import KnowledgeTopic

REPO_ROOT = Path(__file__).resolve().parents[3]
KNOWLEDGE_DIR = REPO_ROOT / "data" / "sample" / "knowledge"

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
