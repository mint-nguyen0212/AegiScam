"""From repo root, set PYTHONPATH=backend then python -m eval.rag.run ..."""

import argparse
import asyncio
import json
import random
import time
from types import SimpleNamespace
from typing import Literal

from app.ai.assistant.context import build_report_context
from app.ai.assistant.grounding import DISCLAIMER
from app.ai.assistant.service import AssistantService
from app.ai.providers.voyage import VoyageEmbedder
from app.ai.retrieval.chunking import RAG, SAMPLE, digest, read
from app.ai.retrieval.index import CachedEncoder, load
from app.ai.retrieval.service import Retriever
from app.schemas.analysis import AnalysisResult
from pydantic import BaseModel, ConfigDict

from eval.rag.budget import GEN, ROOT, BudgetStop, Ledger, secret
from eval.rag.metrics import fact_coverage, retrieval_scores, sensitivity_scores, tune

DATA = RAG / "eval"
OUT = ROOT / "eval/results/rag"
MODES = ["m0", "m0_v2", "full", "m1", "m2", "m2_c"]


class Runtime(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: str
    report_fixture_id: str


class Gold(BaseModel):
    required_facts: list[dict]
    relevant_chunk_ids: list[str]
    knowledge_reference_answer: str | None
    should_refuse: bool
    campaign_match_condition: Literal["correct", "incorrect", "none", "unavailable"]
    annotation_status: Literal["draft", "reviewed", "frozen"]


def dataset(split, pilot):
    records = []
    cases = {}
    question_ids = set()
    valid = {c["chunk_id"]: c["slug"] for c in load("kb-v1").chunks}
    reports = read(DATA / "reports.json")
    for s in ("dev", "test"):
        for line in (DATA / f"qa_{s}.jsonl").read_text("utf-8").splitlines():
            row = json.loads(line)
            runtime = Runtime(query=row["query"], report_fixture_id=row["report_fixture_id"])
            gold = Gold.model_validate(row)
            for key in ("case_id", "scenario_cluster_id", "report_fixture_id"):
                if cases.setdefault((key, row[key]), s) != s:
                    raise ValueError("split leakage")
            if row["id"] in question_ids or row["split"] != s or row["corpus_version"] != "kb-v1":
                raise ValueError("invalid dataset")
            question_ids.add(row["id"])
            ids = set(gold.relevant_chunk_ids)
            supports = set()
            for fact in row["required_facts"]:
                refs = fact.get("supporting_chunk_ids", [])
                if fact["source"] not in ("K", "E", "policy") or (fact["source"] == "K") != bool(
                    refs
                ):
                    raise ValueError("invalid fact provenance")
                supports.update(refs)
            if (
                ids != supports
                or len(ids) != len(gold.relevant_chunk_ids)
                or bool(ids) != row["requires_knowledge"]
                or bool(ids) != bool(gold.knowledge_reference_answer)
                or set(row["relevant_document_ids"]) != {valid.get(i) for i in ids}
                or not ids <= valid.keys()
                or not row["is_synthetic"]
            ):
                raise ValueError("invalid gold")
            report = AnalysisResult.model_validate(reports[runtime.report_fixture_id])
            if s != split:
                continue
            if not pilot and gold.annotation_status != "frozen":
                raise ValueError("Freeze reviewed labels before official experiments")
            records.append((row["id"], runtime, gold, build_report_context(report)))
    return records


class Approved:
    async def get_campaigns(self, ids):
        return [
            SimpleNamespace(campaign_id=c["id"], status=c["status"])
            for c in read(SAMPLE / "campaigns/campaigns.sample.json")
            if c["id"] in ids
        ]


class EmptyStore:
    async def load_history(self, *args):
        return []

    async def save_message(self, *args):
        pass


class Generator:
    def __init__(self, ledger):
        self.ledger = ledger

    async def chat(self, *, system, messages):
        return await self.ledger.complete(
            [dict(role="system", content=system)] + [m.model_dump() for m in messages]
        )


def append(path, row):
    with path.open("a", encoding="utf-8") as out:
        print(json.dumps(row, ensure_ascii=False, allow_nan=False), file=out)


async def run(args):
    if args.pilot and args.split != "dev":
        raise ValueError("pilots use dev only")
    records = dataset(args.split, args.pilot)
    lines = (DATA / f"qa_{args.split}.jsonl").read_text("utf-8").splitlines()
    cases = {r["id"]: r["case_id"] for r in map(json.loads, lines)}
    idx = load("kb-v1")
    folder = OUT / args.run
    folder.mkdir(parents=True, exist_ok=args.resume)
    files = [
        DATA / "reports.json",
        DATA / f"qa_{args.split}.jsonl",
        RAG / "indexes/kb-v1/manifest.json",
        *sorted((ROOT / "backend/app/ai/prompts").glob("*.md")),
    ]
    options = {k: v for k, v in vars(args).items() if k != "resume"}
    manifest = dict(**options, model=GEN, hashes={p.name: digest(p.read_bytes()) for p in files})
    manifest_path = folder / "manifest.json"
    if args.resume:
        if not manifest_path.exists() or read(manifest_path) != manifest:
            raise ValueError("Cannot resume a different configuration")
    else:
        manifest_path.write_text(json.dumps(manifest, indent=2), "utf-8")

    def existing(name):
        path = folder / name
        return (
            [json.loads(s) for s in path.read_text("utf-8").splitlines()] if path.exists() else []
        )

    def keys(records):
        return {(r["id"], r["mode"]) for r in records}

    ranked_keys = keys(existing("retrieval.jsonl"))
    done = (
        keys(existing("generation.jsonl"))
        if args.generate
        else (ranked_keys | keys(existing("errors.jsonl")))
    )
    if args.pilot and args.generate:
        records = [r for r in records if r[0] in ("dev-07-0", "dev-19-1", "dev-13-1")]
    ledger = Ledger()
    generator = AssistantService(provider=Generator(ledger), chat_store=EmptyStore())
    voyage = VoyageEmbedder(api_key=secret("VOYAGE_API_KEY"))
    encoder = CachedEncoder(voyage)
    rows = existing("retrieval.jsonl")
    try:
        # Batch unique synthetic queries. No gold labels, IDs or report content in cache keys.
        from app.ai.retrieval.service import query_for

        batch_start = time.perf_counter()
        await encoder.embed_retrieval(
            [query_for(q.query, ctx, m) for _, q, _, ctx in records for m in ("m1", "m2")], "query"
        )
        (folder / "embedding.json").write_text(
            json.dumps(
                dict(
                    batch_with_cache_ms=1000 * (time.perf_counter() - batch_start),
                    network=encoder.events,
                )
            ),
            "utf-8",
        )
        for ident, q, gold, base in records:
            modes = MODES.copy() if args.generate else MODES[3:]
            random.Random("311" + ident).shuffle(modes)
            for mode in modes:
                if (ident, mode) in done:
                    continue
                start = time.perf_counter()
                before = len(ledger.events)
                row = dict(
                    id=ident,
                    case_id=cases[ident],
                    mode=mode,
                    condition=gold.campaign_match_condition,
                    gold=gold.relevant_chunk_ids,
                    should_refuse=gold.should_refuse,
                )
                try:
                    context, hits = base, []
                    if mode != "m0":
                        retriever = Retriever(idx, encoder, mode, args.k, args.weight)
                        context, hits = await retriever.retrieve(base, q.query, Approved(), row)
                    row["retrieval_ms_cached"] = 1000 * (time.perf_counter() - start)
                    # Ground truth is never passed into retrieval. Trace the actual prompt subset.
                    by_id = {c["chunk_id"]: c for c in idx.chunks}
                    selected = [item for item in context.items if item.kind == "knowledge"]
                    candidates = (
                        idx.chunks
                        if mode == "full"
                        else [by_id[h["chunk_id"]] for h in hits[: args.k]]
                    )
                    sent = candidates[: len(selected)]
                    if [c["text"] for c in sent] != [item.text for item in selected]:
                        raise ValueError("knowledge order mismatch")
                    row["prompt_chunk_ids"] = [c["chunk_id"] for c in sent]
                    row["knowledge_chars"] = sum(len(item.text) for item in selected)
                    row["knowledge_truncated"] = len(selected) < len(candidates)
                    if hits:
                        row["prompt_fact_coverage"] = fact_coverage(
                            row["prompt_chunk_ids"], gold.required_facts, args.k
                        )
                    if hits and (ident, mode) not in ranked_keys:
                        ranked = [h["chunk_id"] for h in hits]
                        row.update(
                            hits=hits,
                            scores=retrieval_scores(ranked, row["gold"], gold.required_facts),
                        )
                        if mode == "m2_c" and args.split == "test" and args.weight == 0:
                            row["sensitivity_scores"] = sensitivity_scores(
                                hits, row["gold"], gold.required_facts
                            )
                        rows.append(row.copy())
                        append(folder / "retrieval.jsonl", row)
                    if args.generate:
                        gen_start = time.perf_counter()
                        response = await generator.answer(
                            context=context, session_id=None, message=q.query
                        )
                        row.update(
                            generation_ms=1000 * (time.perf_counter() - gen_start),
                            query=q.query,
                            contexts=[f"[{c.ref}] {c.text}" for c in context.items],
                            response=response.reply.removesuffix(DISCLAIMER).strip(),
                            grounded=response.is_grounded,
                            citations=[c.model_dump() for c in response.citations],
                            reference=gold.knowledge_reference_answer,
                        )
                except BudgetStop:
                    row["error"] = "BudgetStop"
                    raise
                except Exception as exc:
                    row["error"] = type(exc).__name__
                    print(ident, mode, row["error"], flush=True)
                finally:
                    row["ms"] = round(1000 * (time.perf_counter() - start))
                    row["events"] = ledger.events[before:]
                    if args.generate or "error" in row:
                        append(
                            folder / "generation.jsonl"
                            if args.generate
                            else folder / "errors.jsonl",
                            row,
                        )
            print(ident, ledger.total() / 1e9, flush=True)
        if args.split == "dev" and not args.generate and len(rows) == 3 * len(records):
            (folder / "grid.json").write_text(json.dumps(tune(rows), indent=2), "utf-8")
    finally:
        await voyage.aclose()
        (folder / "cost.json").write_text(json.dumps(ledger.events, indent=2), "utf-8")


if __name__ == "__main__":
    import re

    p = argparse.ArgumentParser()
    p.add_argument("run")
    p.add_argument("--pilot", action="store_true")
    p.add_argument("--resume", action="store_true")
    p.add_argument("--generate", action="store_true")
    p.add_argument("--split", choices=["dev", "test"], default="dev")
    p.add_argument("--k", type=int, choices=[1, 3, 5], default=3)
    p.add_argument("--weight", type=float, choices=[0, 0.02, 0.05, 0.1, 0.15], default=0.05)
    args = p.parse_args()
    if not re.fullmatch("[a-z0-9_-]+", args.run):
        p.error("invalid run ID")
    asyncio.run(run(args))
