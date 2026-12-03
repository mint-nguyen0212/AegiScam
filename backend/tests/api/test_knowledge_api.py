"""GET /api/knowledge/topics và /api/knowledge/topics/{slug} (T-13G).

Nội dung đọc từ `data/sample/knowledge/*.md`. Không cần DB và không gọi LLM.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.schemas.errors import ErrorResponse
from app.schemas.knowledge import KnowledgeTopic, KnowledgeTopicSummary
from app.services import knowledge as knowledge_service
from app.services.knowledge import KnowledgeContentError, load_topics, parse_topic_text

KNOWLEDGE_DIR = Path(__file__).resolve().parents[3] / "data" / "sample" / "knowledge"
FILE_SLUGS = sorted(p.stem for p in KNOWLEDGE_DIR.glob("*.md"))

VALID_FILE = """---
slug: bai-thu
title: Bài thử
scenario_family: other_scam
summary: Tóm tắt thử.
is_sample: true
---

## Dấu hiệu

Nội dung.
"""


@pytest.fixture(autouse=True)
def _fresh_cache() -> Iterator[None]:
    knowledge_service.clear_cache()
    yield
    knowledge_service.clear_cache()


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app())


def _body_after_frontmatter(path: Path) -> str:
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    _, _, rest = text.partition("\n---\n")
    return rest.strip()


def test_there_are_six_topic_files() -> None:
    assert len(FILE_SLUGS) == 6


def test_list_returns_every_topic_without_body(client: TestClient) -> None:
    response = client.get("/api/knowledge/topics")

    assert response.status_code == 200
    rows = response.json()
    assert [row["slug"] for row in rows] == FILE_SLUGS
    for row in rows:
        assert set(row) == {"slug", "title", "scenario_family", "summary"}
        KnowledgeTopicSummary.model_validate(row)


@pytest.mark.parametrize("slug", FILE_SLUGS)
def test_detail_matches_file_content(client: TestClient, slug: str) -> None:
    response = client.get(f"/api/knowledge/topics/{slug}")

    assert response.status_code == 200
    topic = KnowledgeTopic.model_validate(response.json())
    assert topic.slug == slug
    assert topic.is_sample is True
    assert topic.body_markdown == _body_after_frontmatter(KNOWLEDGE_DIR / f"{slug}.md")
    assert topic.body_markdown.startswith("## ")
    assert "slug:" not in topic.body_markdown.splitlines()[0]


def test_list_summary_matches_detail(client: TestClient) -> None:
    for row in client.get("/api/knowledge/topics").json():
        detail = client.get(f"/api/knowledge/topics/{row['slug']}").json()
        for key in ("slug", "title", "scenario_family", "summary"):
            assert detail[key] == row[key]


def test_unknown_slug_returns_404_not_found(client: TestClient) -> None:
    response = client.get("/api/knowledge/topics/khong-ton-tai")

    assert response.status_code == 404
    body = response.json()
    assert body["error"]["code"] == "not_found"
    ErrorResponse.model_validate(body)


@pytest.mark.parametrize(
    "slug",
    [
        "..%2f..%2f.env",
        "..%2fbackend%2f.env",
        "%2e%2e%2f%2e%2e%2fetc%2fpasswd",
        "..\\..\\.env",
        "dau-tu.md",
        "dau-tu%00",
        "DAU-TU",
        "dau_tu",
        "-dau-tu",
        "a" * 101,
    ],
)
def test_malicious_or_malformed_slug_is_rejected(client: TestClient, slug: str) -> None:
    response = client.get(f"/api/knowledge/topics/{slug}")

    assert response.status_code in (404, 422)
    body = response.json()
    ErrorResponse.model_validate(body)
    assert "body_markdown" not in response.text
    assert "SUPABASE" not in response.text


def test_content_is_read_once_and_cached(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[Path] = []
    real_load = knowledge_service.load_topics

    def counting_load(directory: Path) -> dict[str, KnowledgeTopic]:
        calls.append(directory)
        return real_load(directory)

    monkeypatch.setattr(knowledge_service, "load_topics", counting_load)
    for _ in range(3):
        assert client.get("/api/knowledge/topics").status_code == 200
        assert client.get("/api/knowledge/topics/dau-tu").status_code == 200

    assert len(calls) == 1


def test_missing_content_directory_returns_503(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(knowledge_service, "KNOWLEDGE_DIR", tmp_path / "khong-co")

    for url in ("/api/knowledge/topics", "/api/knowledge/topics/dau-tu"):
        response = client.get(url)
        assert response.status_code == 503
        assert response.json()["error"]["code"] == "service_not_configured"


def test_parse_topic_text_builds_topic() -> None:
    topic = parse_topic_text("bai-thu.md", VALID_FILE.replace("\n", "\r\n"))

    assert topic.slug == "bai-thu"
    assert topic.is_sample is True
    assert topic.body_markdown == "## Dấu hiệu\n\nNội dung."


@pytest.mark.parametrize(
    "raw",
    [
        "## Không có frontmatter\n",
        "---\nslug: bai-thu\n",
        VALID_FILE.replace("slug: bai-thu", "slug: Bai Thu"),
        VALID_FILE.replace("scenario_family: other_scam", "scenario_family: khong_co"),
        VALID_FILE.replace("title: Bài thử", "title: A\ntitle: B"),
        VALID_FILE.replace("title: Bài thử", "Dòng không có dấu hai chấm"),
        VALID_FILE.replace("is_sample: true\n", ""),
    ],
)
def test_parse_topic_text_rejects_bad_input(raw: str) -> None:
    with pytest.raises(KnowledgeContentError):
        parse_topic_text("bai-thu.md", raw)


def test_load_topics_requires_slug_to_match_filename(tmp_path: Path) -> None:
    (tmp_path / "ten-khac.md").write_text(VALID_FILE, encoding="utf-8")

    with pytest.raises(KnowledgeContentError, match="khác tên file"):
        load_topics(tmp_path)


def test_load_topics_sorts_by_slug_and_ignores_other_files(tmp_path: Path) -> None:
    (tmp_path / "bai-thu.md").write_text(VALID_FILE, encoding="utf-8")
    (tmp_path / "a-bai.md").write_text(VALID_FILE.replace("bai-thu", "a-bai"), encoding="utf-8")
    (tmp_path / ".gitkeep").write_text("", encoding="utf-8")

    assert list(load_topics(tmp_path)) == ["a-bai", "bai-thu"]
