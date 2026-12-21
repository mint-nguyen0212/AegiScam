"""Immutable float32 vectors. No network access when loading."""

import json
import re
import time
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Protocol

import numpy as np

from app.ai.retrieval.chunking import RAG, apply_mapping, build_chunks, digest, read

MODEL = "voyage-4-lite"
DIM = 1024
CACHE = RAG.parents[1] / ".rag-cache"


class Encoder(Protocol):
    async def embed_retrieval(self, texts: list[str], input_type: str) -> list[list[float]]: ...


def normalized(values, count):
    matrix = np.asarray(values, dtype=np.float32)
    if matrix.shape != (count, DIM) or not np.isfinite(matrix).all():
        raise ValueError("invalid embedding")
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    if not np.isfinite(norms).all() or (norms == 0).any():
        raise ValueError("bad norm")
    return matrix / norms


def canonical():
    return apply_mapping(build_chunks(), read(RAG / "campaign_knowledge.json"))


def index_dir(version):
    if not re.fullmatch("[a-z0-9-]+", version):
        raise ValueError("invalid index version")
    return RAG / "indexes" / version


@dataclass(frozen=True)
class Index:
    chunks: list[dict]
    vectors: np.ndarray


@lru_cache(maxsize=2)
def load(version: str) -> Index:
    folder = index_dir(version)
    manifest = read(folder / "manifest.json")
    if (manifest["version"], manifest["model"], manifest["dimensions"]) != (version, MODEL, DIM):
        raise ValueError("wrong index")
    for name in ("chunks.jsonl", "vectors.npy"):
        if digest((folder / name).read_bytes()) != manifest["sha256"][name]:
            raise ValueError("checksum mismatch")
    chunks = [
        json.loads(line) for line in (folder / "chunks.jsonl").read_text("utf-8").splitlines()
    ]
    if not chunks or chunks != canonical() or len({c["chunk_id"] for c in chunks}) != len(chunks):
        raise ValueError("stale knowledge")
    matrix = np.load(folder / "vectors.npy", allow_pickle=False)
    if matrix.dtype != np.float32 or not np.allclose(normalized(matrix, len(chunks)), matrix):
        raise ValueError("invalid vectors")
    matrix.flags.writeable = False
    return Index(chunks, matrix)


class CachedEncoder:
    """Offline builds and synthetic eval only. Never persist live chat queries."""

    def __init__(self, encoder: Encoder, folder: Path = CACHE / "vectors"):
        self.encoder = encoder
        self.events = []
        self.folder = folder
        folder.mkdir(parents=True, exist_ok=True)

    async def embed_retrieval(self, texts, input_type):
        files = [
            self.folder / (digest(f"{MODEL}:{DIM}:{input_type}:v1:{s}".encode()) + ".npy")
            for s in texts
        ]
        missing = {f: s for f, s in zip(files, texts, strict=True) if not f.exists()}
        if missing:
            start = time.perf_counter()
            batch = await self.encoder.embed_retrieval(list(missing.values()), input_type)
            self.events.append(dict(count=len(missing), ms=1000 * (time.perf_counter() - start)))
            normalized(batch, len(missing))
            for f, v in zip(missing, batch, strict=True):
                np.save(f, np.asarray(v, dtype=np.float32), allow_pickle=False)
        return [np.load(f, allow_pickle=False).tolist() for f in files]
