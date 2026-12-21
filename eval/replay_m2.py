"""Loopback-only CS311 acceptance replay. No database, model calls or persisted sessions."""

import asyncio
import json
from datetime import UTC, datetime

from app.ai.assistant.context import build_report_context
from app.ai.assistant.grounding import DISCLAIMER, REFUSAL_MESSAGE, REFUSAL_TOKEN
from app.ai.privacy.injection import wrap_untrusted
from app.ai.retrieval.sanitization import clean
from app.ai.retrieval.service import query_for
from app.api import assistant, knowledge, reports
from app.core import deps
from app.core.config import Settings
from app.repositories.reports import ReportDetail
from app.schemas.analysis import AnalysisResult
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient

from eval.rag.demo import Replay, Reports
from eval.rag.run import Approved, EmptyStore
from eval.report_cs311 import FINAL, ROOT, RUN, read, rows


def settings():
    return Settings(
        _env_file=None,
        AI_MODE="real",
        ASSISTANT_RAG_ENABLED=True,
        ASSISTANT_RAG_MODE="m2",
        KNOWLEDGE_TOP_K=5,
        KNOWLEDGE_CAMPAIGN_LAMBDA=0.02,
        KNOWLEDGE_INDEX_VERSION="kb-v1",
    )


class Recorded(Replay):
    async def chat(self, *, system, messages):
        for r in self.answers:
            if (
                messages[-1].content == wrap_untrusted(clean(r["query"]))
                and "\n".join(r["contexts"]) in system
            ):
                if r["grounded"]:
                    return r["response"]
                return REFUSAL_TOKEN if r["response"] == REFUSAL_MESSAGE else ""
        raise HTTPException(422, "Replay requires a recorded question and context")


def create_demo():
    app = FastAPI()
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )

    for module in (reports, assistant, knowledge):
        app.include_router(module.router)

    @app.middleware("http")
    async def readonly(request: Request, call_next):
        if request.method not in ("GET", "OPTIONS") and (
            request.method != "POST" or request.url.path != "/api/assistant/chat"
        ):
            return JSONResponse({"detail": "Replay only"}, status_code=403)
        return await call_next(request)

    answers = [x for x in rows(FINAL / "generation.jsonl") if x["mode"] == "m2"]
    assert len(answers) == 32
    provider = Recorded(answers)
    store = Reports()
    fixtures = read(ROOT / "data/rag/eval/reports.json")
    for x in answers:
        result = AnalysisResult.model_validate(fixtures[x["id"].rsplit("-", 1)[0]])
        rid = build_report_context(result).scope_id
        store.records[rid] = ReportDetail(
            report_id=rid,
            status="completed",
            created_at=datetime(2026, 12, 21, tzinfo=UTC),
            result=result,
        )

    async def allow():
        return True

    app.dependency_overrides = {
        deps.get_settings: settings,
        deps.get_report_store: lambda: store,
        deps.get_report_reader: lambda: store,
        deps.get_evidence_storage: lambda: object(),
        deps.get_chat_provider: lambda: provider,
        deps.get_budget_gate: lambda: allow,
        deps.get_chat_store: EmptyStore,
        deps.get_campaign_repository: Approved,
    }
    return app


def check():
    app = create_demo()
    provider = app.dependency_overrides[deps.get_chat_provider]()
    store = app.dependency_overrides[deps.get_report_store]()
    retriever = deps.get_retriever(settings(), provider)
    records = []
    with TestClient(app) as client:
        assert client.post("/api/analyze").status_code == 403
        for x in provider.answers:
            rid = next(i for i in store.records if i.endswith(x["id"].split("-")[1]))
            base = build_report_context(store.records[rid].result)
            question = x["query"]
            ctx, hits = asyncio.run(retriever.retrieve(base, question, Approved()))
            assert [h["chunk_id"] for h in hits] == [h["chunk_id"] for h in x["hits"]]
            assert all(h["score"] == h["dense"] and h["affinity"] == 0 for h in hits)
            assert ctx.render() == "\n".join(x["contexts"])
            assert client.get("/api/reports/" + rid).status_code == 200
            response = client.post(
                "/api/assistant/chat", json=dict(report_id=rid, message=question)
            )
            assert response.status_code == 200, (x["id"], response.status_code)
            data = response.json()
            assert data["is_grounded"] == x["grounded"], x["id"]
            assert data["citations"] == x["citations"], x["id"]
            assert data["reply"].removesuffix(DISCLAIMER).strip() == x["response"], x["id"]
            for c in data["citations"]:
                if c["kind"] == "knowledge":
                    slug, anchor = c["ref"].split("#")
                    assert client.get("/api/knowledge/topics/" + slug).status_code == 200
                    assert any(
                        z["slug"] == slug and z["anchor"] == anchor for z in retriever.index.chunks
                    )
            records.append(
                dict(
                    id=x["id"],
                    report_id=rid,
                    query=question,
                    summary=base.summary,
                    condition=x["condition"],
                    scenario=base.scenario,
                    retrieval_query=query_for(question, base, "m2"),
                    top5=hits[:5],
                    prompt_ids=x["prompt_chunk_ids"],
                    answer=x["response"],
                    citations=data["citations"],
                    grounded=x["grounded"],
                    retrieval_fallback=False,
                    original_ms=x["ms"],
                    replay_ms=round(response.elapsed.total_seconds() * 1000, 2),
                    check="PASS: cached ranking, context, reply, grounding and sources match",
                )
            )
    output = RUN / "acceptance_m2"
    output.mkdir(exist_ok=True)
    (output / "traces.json").write_text(json.dumps(records, ensure_ascii=False, indent=2), "utf8")
    print("Replay passed", len(records))


if __name__ == "__main__":
    check()
