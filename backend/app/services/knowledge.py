"""Nạp bài kiến thức từ `data/sample/knowledge/*.md` (T-13G, P1).

Mỗi file có frontmatter kiểu `key: value` (một dòng mỗi khóa) giữa hai dòng `---`, theo đúng
bố cục mà `tests/ai/test_knowledge_content.py` kiểm tra. Các bài được đọc một lần và giữ trong
bộ nhớ. Truy vấn theo slug chỉ tra bảng đã nạp, không ghép slug vào đường dẫn file, nên không có
nguy cơ path traversal.
"""

from __future__ import annotations

import logging
import re
from functools import lru_cache
from pathlib import Path
from typing import Any, Final

from app.schemas.knowledge import KnowledgeTopic, KnowledgeTopicSummary

logger = logging.getLogger("app.knowledge")

# backend/app/services/knowledge.py -> gốc repo. Không phụ thuộc thư mục chạy lệnh.
REPO_ROOT: Final = Path(__file__).resolve().parents[3]
KNOWLEDGE_DIR: Final = REPO_ROOT / "data" / "sample" / "knowledge"

_FRONTMATTER_KEY: Final = re.compile(r"[a-z_]+")


class KnowledgeContentError(Exception):
    """Thư mục hoặc file kiến thức thiếu hay sai định dạng."""


def parse_topic_text(name: str, raw: str) -> KnowledgeTopic:
    """Tách frontmatter và thân bài, dựng `KnowledgeTopic` đã được Pydantic kiểm tra."""
    lines = raw.replace("\r\n", "\n").lstrip("\ufeff").split("\n")
    if not lines or lines[0].strip() != "---":
        raise KnowledgeContentError(f"{name}: thiếu dòng mở frontmatter '---'")
    try:
        end = lines.index("---", 1)
    except ValueError as exc:
        raise KnowledgeContentError(f"{name}: thiếu dòng đóng frontmatter '---'") from exc

    meta: dict[str, Any] = {}
    for line in lines[1:end]:
        if not line.strip():
            continue
        key, sep, value = line.partition(":")
        if not sep or not _FRONTMATTER_KEY.fullmatch(key):
            raise KnowledgeContentError(f"{name}: dòng frontmatter không hợp lệ: {line!r}")
        if key in meta:
            raise KnowledgeContentError(f"{name}: khóa frontmatter bị trùng: {key}")
        value = value.strip()
        meta[key] = (value == "true") if value in ("true", "false") else value

    body = "\n".join(lines[end + 1 :]).strip()
    try:
        return KnowledgeTopic(**meta, body_markdown=body)
    except ValueError as exc:
        raise KnowledgeContentError(f"{name}: frontmatter không đúng schema") from exc


def load_topics(directory: Path) -> dict[str, KnowledgeTopic]:
    """Đọc mọi file `.md` trong thư mục, trả bảng slug → bài, sắp theo slug."""
    if not directory.is_dir():
        raise KnowledgeContentError("không tìm thấy thư mục nội dung kiến thức")
    topics: dict[str, KnowledgeTopic] = {}
    for path in sorted(directory.glob("*.md")):
        topic = parse_topic_text(path.name, path.read_text(encoding="utf-8"))
        if topic.slug != path.stem:
            raise KnowledgeContentError(f"{path.name}: slug trong frontmatter khác tên file")
        if topic.slug in topics:
            raise KnowledgeContentError(f"{path.name}: slug bị trùng")
        topics[topic.slug] = topic
    return dict(sorted(topics.items()))


@lru_cache(maxsize=1)
def _cached_topics() -> dict[str, KnowledgeTopic]:
    try:
        topics = load_topics(KNOWLEDGE_DIR)
    except (KnowledgeContentError, OSError):
        logger.exception("Không nạp được nội dung kiến thức")
        raise
    logger.info("Đã nạp %d bài kiến thức", len(topics))
    return topics


def clear_cache() -> None:
    """Xóa bộ nhớ đệm (dùng trong test)."""
    _cached_topics.cache_clear()


def list_topic_summaries() -> list[KnowledgeTopicSummary]:
    return [
        KnowledgeTopicSummary(
            slug=t.slug, title=t.title, scenario_family=t.scenario_family, summary=t.summary
        )
        for t in _cached_topics().values()
    ]


def get_topic(slug: str) -> KnowledgeTopic | None:
    """Tra theo bảng đã nạp. Slug lạ hoặc độc hại chỉ trả None."""
    return _cached_topics().get(slug)
