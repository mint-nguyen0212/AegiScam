from unittest.mock import AsyncMock

import httpx
import pytest

from eval.rag.budget import GEN, BudgetStop, Ledger
from eval.rag.metrics import score
from eval.rag.run import dataset


def test_dataset():
    assert len(dataset("dev", True)) == 16
    assert len(dataset("test", True)) == 32


def test_metrics():
    assert not score(["b"], [], 1)
    assert score(["a", "b"], ["b", "c"], 3) == dict(hit=1, precision=1 / 3, recall=0.5, rr=0.5)


def test_budget(tmp_path):
    path = tmp_path / "ledger"
    ledger = Ledger(path)
    ledger.reserve("first", GEN, ledger.limit)
    with pytest.raises(BudgetStop):
        Ledger(path).reserve("second", GEN, 1)


@pytest.mark.asyncio
async def test_budget_retry_cache(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "offline")
    monkeypatch.setattr("eval.rag.budget.asyncio.sleep", AsyncMock())
    path = tmp_path / "calls"
    ledger = Ledger(path)
    request = httpx.Request("POST", "https://example.invalid")
    success = httpx.Response(
        200,
        request=request,
        json={
            "choices": [{"message": {"content": "ok"}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 120, "completion_tokens": 10, "cost": 0.000045},
        },
    )
    post = AsyncMock(side_effect=[httpx.ReadTimeout("timeout"), success])
    monkeypatch.setattr(httpx.AsyncClient, "post", post)
    assert await ledger.complete([]) == "ok"
    reserved = ledger.events[0]["cost_nano"]
    assert ledger.total() == reserved + 45000
    assert await Ledger(path).complete([]) == "ok"
    assert post.await_count == 2


def test_unreviewed_never_in_official_run(tmp_path, monkeypatch):
    import shutil

    from eval.rag import run

    for name in ("reports.json", "qa_dev.jsonl", "qa_test.jsonl"):
        shutil.copyfile(run.DATA / name, tmp_path / name)
    dev = tmp_path / "qa_dev.jsonl"
    dev.write_text(dev.read_text("utf-8").replace('"frozen"', '"draft"'), "utf-8")
    monkeypatch.setattr(run, "DATA", tmp_path)
    with pytest.raises(ValueError, match="Freeze"):
        dataset("dev", False)


def test_sources():
    from app.ai.retrieval.chunking import RAG, read

    registry = read(RAG / "sources.json")
    assert len({r["id"] for r in registry}) == len(registry) == 20
    for row in registry:
        assert row["status"] in {"unverified", "conflicting", "located", "verified", "unavailable"}
        if row["status"] in {"located", "verified"}:
            assert row["url"].startswith("https://")


@pytest.mark.parametrize("split", ["dev", "test"])
def test_review_v2(split, tmp_path, monkeypatch):
    import csv

    from eval.rag import review

    monkeypatch.setattr(review, "OUT", tmp_path)
    review.export(split)
    with review.sheet_path(split).open(encoding="utf-8-sig", newline="") as f:
        actual = list(csv.DictReader(f))
    assert all(not r["approve"] for r in actual)
    assert actual == [fields for _, fields in review.review_rows(split)]
    with pytest.raises(FileExistsError):
        review.export(split)


def test_invalid_gold_and_duplicate_ids(tmp_path, monkeypatch):
    import json
    import shutil

    from eval.rag import run

    for name in ("reports.json", "qa_dev.jsonl", "qa_test.jsonl"):
        shutil.copyfile(run.DATA / name, tmp_path / name)
    monkeypatch.setattr(run, "DATA", tmp_path)
    file = tmp_path / "qa_dev.jsonl"
    original = file.read_text("utf-8").splitlines()
    file.write_text("\n".join(original + [original[0]]), "utf-8")
    with pytest.raises(ValueError, match="invalid dataset"):
        dataset("dev", True)
    bad = json.loads(original[0])
    bad["required_facts"][0]["supporting_chunk_ids"] = []
    file.write_text("\n".join([json.dumps(bad)] + original[1:]), "utf-8")
    with pytest.raises(ValueError, match="provenance"):
        dataset("dev", True)
