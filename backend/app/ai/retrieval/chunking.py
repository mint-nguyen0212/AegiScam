"""Deterministic build from the same topics used by the public knowledge pages."""

import hashlib
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

from app.ai.retrieval.sanitization import clean
from app.services.knowledge import load_topics

DATA = Path(__file__).resolve().parents[4] / "data"
RAG = DATA / "rag"
SAMPLE = DATA / "sample"
BANK = "mao-danh-ngan-hang-co-quan"
SECTIONS = ("scenario", "signals", "checklist", "verify", "incident_response")
LIMIT = 1000


def digest(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def read(path: Path):
    return json.loads(path.read_text("utf-8"))


def anchor(title: str) -> str:
    folded = unicodedata.normalize("NFD", title.lower().replace("đ", "d"))
    ascii_title = "".join(c for c in folded if not unicodedata.combining(c))
    return "muc-" + re.sub("[^a-z0-9]+", "-", ascii_title).strip("-")


def parts(body: str):
    group = ""
    for line in body.splitlines():
        if not line.strip():
            continue
        if len(line) > LIMIT:
            if group:
                yield group
                group = ""
            while len(line) > LIMIT:
                end = line.rfind(". ", 0, LIMIT) + 1 or LIMIT
                yield line[:end]
                line = line[max(1, end - 120) :] if end > 240 else line[end:]
        if len(group) + len(line) + 1 > LIMIT and group:
            yield group
            group = ""
        group = (group + "\n" + line).strip()
    if group:
        yield group


def build_chunks():
    topics = load_topics(SAMPLE / "knowledge")
    chunks = []
    for slug, topic in sorted(topics.items()):
        seen = Counter()
        for section in re.split(r"(?m)^#{2,3} ", topic.body_markdown)[1:]:
            title, _, body = section.partition("\n")
            if title.startswith("Nguồn"):
                continue
            kind = next(
                (
                    k
                    for pattern, k in zip(
                        (
                            "Kịch bản",
                            "Dấu hiệu",
                            "Checklist|Nguyên tắc",
                            "Cách xác minh",
                            "Nếu bạn",
                        ),
                        SECTIONS,
                        strict=True,
                    )
                    if re.match(pattern, title)
                ),
                None,
            )
            if not kind:
                raise ValueError(title)
            base = anchor(title)
            seen[base] += 1
            ref = base if seen[base] == 1 else f"{base}-{seen[base]}"
            lines = []
            for line in body.splitlines():
                if line.lstrip().startswith(">") or "giả lập" in line or "Thông tư 50" in line:
                    continue
                line = line.split("Thực chất đây thường là cùng")[0]
                lines.append(clean(re.sub(r"\[([^]]+)\]\(/[^)]*\)", r"\1", line)))
            body = "\n".join(lines)
            if slug == BANK and kind == "scenario":
                intro, identity, threat = body.split("- **")
                groups = {"identity": intro + "- **" + identity, "threat": intro + "- **" + threat}
            elif "**Bẫy kép sau" in body:
                first, second = body.split("**Bẫy kép sau")
                groups = {"main": first, "recovery": "**Bẫy kép sau" + second}
            else:
                groups = {"main": body}
            for key, group in groups.items():
                for n, content in enumerate(parts(group)):
                    part = key if n == 0 else f"{key}-{n + 1}"
                    text = f"{topic.title} — {title}\n{content}"
                    chunks.append(
                        dict(
                            chunk_id=f"{slug}:{ref}:{part}",
                            slug=slug,
                            anchor=ref,
                            section_type=kind,
                            part=part,
                            scenario_family=str(topic.scenario_family),
                            is_sample=topic.is_sample,
                            text=text,
                            content_hash=digest(text.encode()),
                            source=f"data/sample/knowledge/{slug}.md",
                        )
                    )
    values = read(SAMPLE / "campaigns/blocklist_entities.sample.json")
    if any(row["value"] in c["text"] for row in values for c in chunks):
        raise ValueError("sample entity leaked")
    return chunks


def apply_mapping(chunks, rows):
    approved = {
        c["id"]
        for c in read(SAMPLE / "campaigns/campaigns.sample.json")
        if c["status"] == "approved"
    }
    for c in chunks:
        c["affinity"] = {}
    keys = set()
    for row in sorted(rows, key=lambda x: 2 if x.get("chunk_id") else int("section_type" in x)):
        cid = row["campaign_id"]
        selector = {k: row[k] for k in ("slug", "section_type", "chunk_id") if k in row}
        key = (cid, *selector.items())
        targets = [c for c in chunks if all(c[k] == v for k, v in selector.items())]
        if cid not in approved or "slug" not in selector or not targets or key in keys:
            raise ValueError(key)
        keys.add(key)
        weight = {"primary": 1, "related": 0.5, "response": 0.5, "none": 0}[row["relation_type"]]
        if row["reviewed"] is True:
            for c in targets:
                c["affinity"][cid] = weight
    return chunks
