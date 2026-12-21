"""Shared production and evaluation ranker. The caller owns approval checks."""

import asyncio
import logging
from dataclasses import replace
from time import perf_counter

from app.ai.assistant.context import ChatContext, ContextItem
from app.ai.retrieval.index import MODEL, Encoder, Index, load, normalized
from app.ai.retrieval.sanitization import clean

log = logging.getLogger("app.retrieval")


def query_for(question: str, context: ChatContext, mode: str) -> str:
    fields = [clean(question)]
    if mode in ("m2", "m2_c") and context.scope == "report" and context.scenario:
        fields.extend([context.scenario, clean(context.summary)[:400]])
        fields.extend(clean(x)[:150] for x in context.actions[:3])
    return "\n".join(fields)


def rank(index: Index, vector, candidate: str | None, weight: float, timings=None):
    started = perf_counter()
    scores = index.vectors @ normalized([vector], 1)[0]
    scored = perf_counter()
    hits = []
    for c, score in zip(index.chunks, scores, strict=True):
        affinity = c["affinity"].get(candidate, 0)
        hits.append(
            dict(
                chunk_id=c["chunk_id"],
                dense=float(score),
                affinity=affinity,
                score=float(score) + weight * affinity,
            )
        )
    hits.sort(key=lambda h: (-h["score"], h["chunk_id"]))
    if timings is not None:
        timings.update(
            vector_ms=1000 * (scored - started), ranking_ms=1000 * (perf_counter() - scored)
        )
    return hits


def safe_context(context):
    remaining = {"campaign": 1600, "evidence_span": 5000}
    items = []
    for item in context.items:
        if item.kind not in remaining:
            continue
        text = clean(item.text)[: remaining[item.kind]]
        if text:
            items.append(replace(item, text=text))
            remaining[item.kind] -= len(text)
    return replace(context, items=tuple(items), v2=True)


def preload(version):
    try:
        return load(version)
    except Exception as exc:
        log.warning("knowledge_unavailable type=%s", type(exc).__name__)
        return None


class Retriever:
    def __init__(
        self,
        index: Index | None,
        encoder: Encoder,
        mode: str = "m2_c",
        k: int = 3,
        weight: float = 0.05,
        timeout: float = 5,
    ):
        self.index = index
        self.encoder = encoder
        self.mode = mode
        self.k = k
        self.weight = weight
        self.timeout = timeout

    async def retrieve(self, context, question, campaigns=None, timings=None):
        base = safe_context(context)
        if self.mode == "m0_v2":
            return base, []
        idx = self.index
        if idx is None:
            raise ValueError("index unavailable")
        if self.mode == "full":
            chosen = idx.chunks
            hits = []
        else:
            if getattr(self.encoder, "embedding_model", MODEL) != MODEL:
                raise ValueError("encoder mismatch")
            query = query_for(question, context, self.mode)
            start = perf_counter()
            [vector] = await self.encoder.embed_retrieval([query], "query")
            if timings is not None:
                timings["query_vector_ms"] = 1000 * (perf_counter() - start)
            candidate = context.candidate if self.mode == "m2_c" else None
            if candidate and context.scope == "report":
                try:
                    approved = await campaigns.get_campaigns([candidate]) if campaigns else []
                except Exception as exc:
                    log.warning("approval_unavailable type=%s", type(exc).__name__)
                    approved = []
                if not any(c.campaign_id == candidate and c.status == "approved" for c in approved):
                    candidate = None
            hits = rank(idx, vector, candidate, self.weight, timings)
            lookup = {c["chunk_id"]: c for c in idx.chunks}
            chosen = [lookup[h["chunk_id"]] for h in hits[: self.k]]
        remaining = 32000 if self.mode == "full" else 4000
        items = list(base.items)
        for i, c in enumerate(chosen, 1):
            if len(c["text"]) > remaining:
                if self.mode == "full":
                    raise ValueError("Full budget exceeded")
                break
            remaining -= len(c["text"])
            items.append(
                ContextItem(f"K{i}", "knowledge", c["slug"] + "#" + c["anchor"], c["text"])
            )
        return replace(base, items=tuple(items)), hits

    async def augment(self, context, question, campaigns):
        start = perf_counter()
        try:
            async with asyncio.timeout(self.timeout):
                result, _ = await self.retrieve(context, question, campaigns)
                return result
        except Exception as exc:
            log.warning("knowledge_fallback type=%s", type(exc).__name__)
            return safe_context(context)
        finally:
            log.info("retrieval_ms=%d", 1000 * (perf_counter() - start))
