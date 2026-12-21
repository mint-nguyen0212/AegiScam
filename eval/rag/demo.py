"""Read-only replay of three synthetic cases, on loopback only. No cloud or DB."""

from datetime import UTC, datetime

from app.ai.assistant.grounding import REFUSAL_TOKEN
from app.ai.privacy.injection import wrap_untrusted
from app.ai.retrieval.index import MODEL, CachedEncoder
from app.api import assistant, knowledge, reports
from app.core import deps
from app.core.config import Settings
from app.repositories.reports import ReportDetail
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from eval.rag.run import OUT, Approved, EmptyStore, dataset
from eval.rag.summarize import rows


class Replay:
    embedding_model = MODEL

    def __init__(self, answers):
        self.answers = answers

    async def embed_retrieval(self, texts, input_type):
        class Offline:
            async def embed_retrieval(self, *args):
                raise LookupError("no cached vector")

        return await CachedEncoder(Offline()).embed_retrieval(texts, input_type)

    async def chat(self, *, system, messages):
        for r in self.answers:
            if (
                messages[-1].content == wrap_untrusted(r["query"])
                and "\n".join(r["contexts"]) in system
            ):
                return r["response"] if r["grounded"] else REFUSAL_TOKEN
        return REFUSAL_TOKEN


class Reports:
    def __init__(self):
        self.records = {}

    async def get_report(self, report_id):
        return self.records.get(report_id)

    get_report_detail = get_report

    async def list_evidences(self, report_id):
        return []


def create_demo():
    import json

    from app.ai.retrieval.chunking import RAG
    from app.schemas.analysis import AnalysisResult

    app = FastAPI()
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_methods=["POST", "GET"],
        allow_headers=["Content-Type"],
    )
    for module in (reports, assistant, knowledge):
        app.include_router(module.router)

    @app.middleware("http")
    async def restrict(request: Request, call_next):
        if request.method not in ("OPTIONS", "GET") and (
            request.method != "POST" or request.url.path != "/api/assistant/chat"
        ):
            return JSONResponse({"detail": "Replay only"}, status_code=403)
        return await call_next(request)

    answers = [
        r
        for r in rows(OUT / "pilot01/generation.jsonl")
        if r["mode"] == "m2_c" and "error" not in r
    ]
    if not answers:
        raise RuntimeError("Run pilot01 first")
    replay = Replay(answers)
    store = Reports()
    fixtures = json.loads((RAG / "eval/reports.json").read_text("utf-8"))
    for ident, q, _, ctx in dataset("dev", True):
        if any(r["id"] == ident for r in answers):
            result = AnalysisResult.model_validate(fixtures[q.report_fixture_id])
            store.records[ctx.scope_id] = ReportDetail(
                report_id=ctx.scope_id,
                status="completed",
                created_at=datetime(2026, 12, 21, tzinfo=UTC),
                result=result,
            )
            print("Replay", f"http://localhost:5173/phan-tich/{ctx.scope_id}", q.query)

    async def allow():
        return True

    app.dependency_overrides = {
        deps.get_report_store: lambda: store,
        deps.get_report_reader: lambda: store,
        deps.get_evidence_storage: lambda: object(),
        deps.get_chat_provider: lambda: replay,
        deps.get_budget_gate: lambda: allow,
        deps.get_chat_store: EmptyStore,
        deps.get_campaign_repository: Approved,
        deps.get_settings: lambda: Settings(
            _env_file=None, AI_MODE="real", ASSISTANT_RAG_ENABLED=True
        ),
    }
    return app


def smoke():
    from fastapi.testclient import TestClient

    app = create_demo()
    with TestClient(app) as client:
        for ident, q, _, ctx in dataset("dev", True):
            if ident not in ("dev-07-0", "dev-13-1", "dev-19-1"):
                continue
            path = "/api/reports/" + ctx.scope_id
            assert client.get(path).status_code == 200
            data = client.post(
                "/api/assistant/chat", json=dict(report_id=ctx.scope_id, message=q.query)
            ).json()
            links = [c["ref"] for c in data["citations"] if c["kind"] == "knowledge"]
            print(ident, data["is_grounded"], links)
            assert bool(links) == (ident != "dev-19-1")
            for link in links:
                assert client.get("/api/knowledge/topics/" + link.split("#")[0]).status_code == 200
        assert client.post("/api/analyze").status_code == 403


if __name__ == "__main__":
    smoke()
