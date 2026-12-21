"""Run from backend with python -m scripts.build_knowledge_index [--embed]."""

import argparse
import asyncio
import json
from collections import Counter
from uuid import uuid4

import numpy as np

from app.ai.providers.config import AIProviderSettings
from app.ai.providers.voyage import VoyageEmbedder
from app.ai.retrieval.chunking import digest
from app.ai.retrieval.index import (
    DIM,
    MODEL,
    CachedEncoder,
    canonical,
    index_dir,
    load,
    normalized,
)


def dump(path, data):
    path.write_bytes((json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode())


async def build(version, embed):
    rows = canonical()
    stats = dict(
        count=len(rows),
        characters=sum(len(c["text"]) for c in rows),
        per_topic=Counter(c["slug"] for c in rows),
    )
    print(stats)
    target = index_dir(version)
    if target.exists():
        load(version)
        return
    if not embed:
        return
    settings = AIProviderSettings()
    if not settings.VOYAGE_API_KEY or settings.VOYAGE_MODEL_ID != MODEL:
        raise ValueError("Voyage configuration missing or mismatched")
    encoder = VoyageEmbedder(api_key=settings.VOYAGE_API_KEY.get_secret_value())
    try:
        values = await CachedEncoder(encoder).embed_retrieval([r["text"] for r in rows], "document")
    finally:
        await encoder.aclose()
    target.parent.mkdir(parents=True, exist_ok=True)
    # A regular sibling inherits project permissions on Windows, unlike a private temp dir.
    folder = target.with_name(f".{version}-{uuid4().hex}")
    folder.mkdir()
    try:
        (folder / "chunks.jsonl").write_bytes(
            "".join(json.dumps(c, ensure_ascii=False) + "\n" for c in rows).encode()
        )
        np.save(folder / "vectors.npy", normalized(values, len(rows)), allow_pickle=False)
        dump(folder / "statistics.json", stats)
        dump(
            folder / "manifest.json",
            dict(
                version=version,
                model=MODEL,
                dimensions=DIM,
                input_type="document",
                normalization="l2",
                sha256={
                    f: digest((folder / f).read_bytes()) for f in ("vectors.npy", "chunks.jsonl")
                },
            ),
        )
        folder.rename(target)
    finally:
        if folder.exists():
            for name in ("chunks.jsonl", "vectors.npy", "statistics.json", "manifest.json"):
                (folder / name).unlink(missing_ok=True)
            folder.rmdir()
    load(version)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", default="kb-v1")
    parser.add_argument("--embed", action="store_true")
    args = parser.parse_args()
    asyncio.run(build(args.version, args.embed))
