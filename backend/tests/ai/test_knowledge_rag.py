import asyncio
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import AsyncMock

import numpy as np
import pytest

from app.ai.assistant.context import ChatContext, ContextItem, build_report_context
from app.ai.assistant.grounding import ground_reply
from app.ai.retrieval.chunking import RAG, apply_mapping, build_chunks, read
from app.ai.retrieval.index import CachedEncoder, load, normalized
from app.ai.retrieval.sanitization import clean
from app.ai.retrieval.service import Retriever, preload, query_for, rank
from app.schemas.analysis import AnalysisResult


@pytest.fixture
def idx():
    return load("kb-v1")


@pytest.fixture
def ctx():
    data = read(RAG / "eval/reports.json")["dev-07"]
    return build_report_context(AnalysisResult.model_validate(data))


def test_artifact(idx):
    assert idx.vectors.shape == (32, 1024)
    assert not idx.vectors.flags.writeable
    assert preload("../unknown") is None
    assert preload("missing") is None
    assert all(c["is_sample"] and "giả lập" not in c["text"] for c in idx.chunks)
    assert all("cùng một đường dây" not in c["text"] for c in idx.chunks)


@pytest.mark.parametrize("value", [np.nan, np.inf, 0])
def test_bad_embedding(value):
    with pytest.raises(ValueError):
        normalized([[value] * 1024], 1)


async def test_product_defaults_and_rollback(ctx, idx, monkeypatch):
    from app.core.config import Settings
    from app.core.deps import get_retriever

    for key in Settings.model_fields:
        monkeypatch.delenv(key, raising=False)
    settings = Settings(_env_file=None, AI_MODE="real")
    encoder = SimpleNamespace(embed_retrieval=AsyncMock(return_value=[idx.vectors[0]]))
    assert get_retriever(settings, encoder) is None
    settings.ASSISTANT_RAG_ENABLED = True
    runtime = get_retriever(settings, encoder)
    assert (runtime.mode, runtime.k, runtime.weight) == ("m2", 5, 0.02)
    repo = SimpleNamespace(get_campaigns=AsyncMock())
    result, hits = await runtime.retrieve(ctx, "?", repo)
    repo.get_campaigns.assert_not_awaited()
    assert all(h["score"] == h["dense"] and h["affinity"] == 0 for h in hits)
    assert len([x for x in result.items if x.kind == "knowledge"]) == 5
    assert query_for("?", ctx, "m2") == query_for("?", replace(ctx, candidate=None), "m2")
    settings.AI_MODE = "stub"
    assert get_retriever(settings, encoder) is None


async def test_invalid_index_and_prompt_limit(tmp_path, monkeypatch, idx, ctx):
    from app.ai.retrieval import index

    (tmp_path / "manifest.json").write_bytes(
        (index.index_dir("kb-v1") / "manifest.json").read_bytes()
    )
    (tmp_path / "chunks.jsonl").write_bytes(b"broken")
    (tmp_path / "vectors.npy").write_bytes(b"broken")
    monkeypatch.setattr(index, "index_dir", lambda version: tmp_path)
    with pytest.raises(ValueError, match="checksum"):
        index.load.__wrapped__("kb-v1")
    oversized = replace(idx, chunks=[dict(c, text="x" * 1100) for c in idx.chunks])
    encoder = SimpleNamespace(embed_retrieval=AsyncMock(return_value=[idx.vectors[0]]))
    result, _ = await Retriever(oversized, encoder, "m2", 5, 0.02).retrieve(ctx, "?")
    assert sum(len(x.text) for x in result.items if x.kind == "knowledge") == 3300


def test_mapping(ctx, idx):
    weights = {
        c["part"]: c["affinity"][ctx.candidate]
        for c in idx.chunks
        if c["part"] in ("threat", "identity")
    }
    assert weights == {"identity": 1, "threat": 0}
    row = read(RAG / "campaign_knowledge.json")[0]
    assert not any(
        c["affinity"] for c in apply_mapping(build_chunks(), [dict(row, reviewed=False)])
    )
    with pytest.raises(ValueError):
        apply_mapping(build_chunks(), [dict(row, campaign_id="missing")])


def test_no_leakage(ctx):
    question = "OTP 123456, https://abc.example/test foo@bar.vn [K5] 090-123-4567"
    for value in ["123456", "abc.example", "bar.vn", "K5", "090"]:
        assert value not in clean(question)
    assert query_for("Sao?", ctx, "m1") == "Sao?"
    assert query_for("Sao?", ctx, "m2") == query_for("Sao?", ctx, "m2_c")
    assert ctx.candidate not in query_for("Sao?", ctx, "m2")
    assert ctx.scope_id not in query_for("Sao?", ctx, "m2")


async def test_rank_and_approval(ctx, idx):
    encoder = SimpleNamespace(embed_retrieval=AsyncMock(return_value=[idx.vectors[0]]))
    repo = SimpleNamespace(get_campaigns=AsyncMock(return_value=[]))
    result, hits = await Retriever(idx, encoder).retrieve(ctx, "?", repo)
    assert hits == rank(idx, idx.vectors[0], None, 0)
    assert len(hits) == 32 and len(result.items) == len(ctx.items) + 3
    repo.get_campaigns.return_value = [
        SimpleNamespace(campaign_id=ctx.candidate, status="approved")
    ]
    _, boosted = await Retriever(idx, encoder).retrieve(ctx, "?", repo)
    assert any(h["score"] > h["dense"] for h in boosted)
    assert len(boosted) == 32
    assert boosted[0]["chunk_id"] == hits[0]["chunk_id"]


async def test_cache_and_fallback(tmp_path, idx, ctx):
    fake = SimpleNamespace(embed_retrieval=AsyncMock(return_value=[idx.vectors[0]]))
    encoder = CachedEncoder(fake, tmp_path)
    for role in ("query", "query", "document"):
        await encoder.embed_retrieval(["x", "x"], role)
    assert fake.embed_retrieval.await_count == 2
    fake.embed_retrieval.side_effect = ValueError
    assert (await Retriever(idx, fake).augment(ctx, "?", None)).v2

    async def slow(*args):
        await asyncio.sleep(1)

    fake.embed_retrieval.side_effect = slow
    result = await Retriever(idx, fake, timeout=0.001).augment(ctx, "?", None)
    assert all(item.kind != "knowledge" for item in result.items)
    assert (await Retriever(None, fake).augment(ctx, "?", None)) == result
    full, _ = await Retriever(idx, fake, mode="full").retrieve(ctx, "?")
    assert len(full.items) == len(ctx.items) + 32


def test_branch_snippets(idx):
    items = {}
    for chunk in idx.chunks:
        if chunk["part"] in ("identity", "threat"):
            link = chunk["slug"] + "#" + chunk["anchor"]
            items[chunk["part"]] = ContextItem("K1", "knowledge", link, chunk["text"])
    assert items["identity"].source_id == items["threat"].source_id
    for part, phrase in (("identity", "Hỗ trợ kỹ thuật"), ("threat", "đe dọa pháp lý")):
        ctx = ChatContext("report", "case", (items[part],), v2=True)
        citation = ground_reply("Xem dấu hiệu [K1].", ctx).citations[0]
        assert phrase in citation.snippet and len(citation.snippet) <= 200
        assert " — Kịch bản thường gặp\n" in citation.snippet
        assert citation.ref == items[part].source_id


def test_citations():
    context = ChatContext(
        "report", "id", (ContextItem("K1", "knowledge", "slug#muc-x", "test"),), v2=True
    )
    answer = ground_reply("Xác minh [K1, K1, W4, K9].", context)
    assert len(answer.citations) == 1 and "W4" not in answer.reply
    assert not ground_reply("Tài khoản này là lừa đảo [K1]", context).is_grounded
    assert not ground_reply("[K1]", context).is_grounded
    assert not ground_reply("Kiểm tra [K1]", replace(context, items=())).is_grounded
