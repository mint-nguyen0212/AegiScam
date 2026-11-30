"""Benchmark provider sinh nội dung và model embedding trên tập dev (B-06).

Chạy tay, không chạy trong CI. Ví dụ (cwd `backend`):
    python ../eval/benchmark.py --candidates=gemini:gemini-3.5-flash-lite,bedrock
    python ../eval/benchmark.py --candidates=bedrock --limit=5 --embed-models=voyage-4-lite
    python ../eval/benchmark.py --candidates=openrouter --embed-models=

Quy tắc:
- Chỉ đọc tập `dev`. Tập `test` chỉ dùng ở B-13, không dùng để chọn model (kiro.md §17).
- Mọi dữ liệu gửi đi là dữ liệu giả lập. Embedding chỉ nhận văn bản dev, không gửi ảnh.
- Không in khóa, không in nội dung đầu vào hay đầu ra. File kết quả chỉ có số liệu tổng hợp.
- Cấu hình đọc từ `backend/.env`. Ứng viên `bedrock` đi qua Lambda proxy. Model Bedrock do
  biến môi trường của Lambda quyết định, nên không chọn được model từ đây.
- JSON hợp lệ đo ở lượt gọi đầu tiên, không tính thử lại (router production thử lại tối đa 2 lần).
"""

from __future__ import annotations

import argparse
import asyncio
import importlib.util
import json
import logging
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import ModuleType
from typing import Any, Literal

from pydantic import BaseModel, Field

REPO_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = REPO_ROOT / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.ai.providers.bedrock_proxy import BedrockProxyProvider  # noqa: E402
from app.ai.providers.config import AIProviderSettings  # noqa: E402
from app.ai.providers.errors import ProviderError  # noqa: E402
from app.ai.providers.gemini import GeminiProvider  # noqa: E402
from app.ai.providers.openrouter import OpenRouterProvider  # noqa: E402
from app.ai.providers.voyage import DEFAULT_EMBEDDING_DIM, VoyageEmbedder  # noqa: E402
from app.schemas.ai_enums import EntityType, ScenarioFamily  # noqa: E402

logger = logging.getLogger("benchmark")

DEV_PATH = REPO_ROOT / "data" / "sample" / "eval" / "dev" / "dev.jsonl"
CAMPAIGNS_PATH = REPO_ROOT / "data" / "sample" / "campaigns" / "campaigns.sample.json"
IMAGES_DIR = REPO_ROOT / "data" / "sample" / "images"
PROMPT_PATH = REPO_ROOT / "eval" / "prompts" / "bench_extract_v1.md"
RESULTS_DIR = REPO_ROOT / "eval" / "results"

PROMPT_VERSION = "bench_extract_v1"
SCAM_STATUSES = frozenset({"known_campaign", "known_campaign_variant", "novel_candidate"})
CHARS_PER_TOKEN = 3.0  # Ước lượng thô cho tiếng Việt. Không phải số đo từ API.
BEDROCK_CALL_LIMIT_PER_RUN = 200  # Trần cục bộ của một lần chạy, không phải bộ đếm production.

# Đơn giá theo USD trên một triệu token. Nguồn đã mở ngày 30/11/2026:
# - Voyage: docs.voyageai.com/docs/pricing
#   (voyage-4-lite 0,02; voyage-4 0,06; 200M token đầu miễn phí).
# - Gemini 3.5 Flash-Lite: aistudio.google.com/docs/pricing
#   (trả phí: 0,30 vào, 2,50 ra; gói Free là 0).
# Đơn giá Nova Lite chưa lấy được từ trang đã mở, nên không khai báo ở đây.
GEMINI_PAID_REFERENCE_PRICE = {"input": 0.30, "output": 2.50}
# Giá niêm yết OpenRouter (USD mỗi triệu token, vào và ra), lấy từ /api/v1/models ngày
# 30/11/2026. Mỗi endpoint có thể có giá khác. Đây chỉ là mức tham chiếu.
OPENROUTER_REFERENCE_PRICE = {
    "mistralai/mistral-small-3.2-24b-instruct": (0.075, 0.20),
    "qwen/qwen3-vl-30b-a3b-instruct": (0.15, 0.60),
    "google/gemini-3.1-flash-lite": (0.25, 1.50),
}
VOYAGE_PRICE = {"voyage-4-lite": 0.02, "voyage-4": 0.06}


def _load_metrics() -> ModuleType:
    path = REPO_ROOT / "eval" / "metrics.py"
    spec = importlib.util.spec_from_file_location("aegis_eval_metrics", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"không nạp được {path}")
    module = importlib.util.module_from_spec(spec)
    # dataclasses cần module đã có trong sys.modules trước khi thực thi.
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


metrics = _load_metrics()


class BenchEntity(BaseModel):
    type: EntityType
    value: str
    role: Literal["suspect", "other"]


class BenchExtraction(BaseModel):
    """Schema đầu ra của benchmark. Không phải schema sản phẩm (B-08 định nghĩa schema riêng)."""

    is_scam: bool = Field(description="true nếu có dấu hiệu lừa đảo rõ ràng")
    scenario_family: ScenarioFamily
    entities: list[BenchEntity]


class BenchCallBudget:
    """Bộ đếm trong bộ nhớ cho một lần chạy benchmark. Không ghi vào Supabase."""

    def __init__(self, limit: int) -> None:
        self._limit = limit
        self._used = 0

    async def allow_call(self) -> bool:
        if self._used >= self._limit:
            return False
        self._used += 1
        return True


@dataclass
class GenerationRun:
    name: str
    rows_total: int = 0
    valid_flags: list[bool] = field(default_factory=list)
    scam_pairs: list[tuple[object, object]] = field(default_factory=list)
    family_pairs: list[tuple[object, object]] = field(default_factory=list)
    entity_pred: list[list[tuple[str, str]]] = field(default_factory=list)
    entity_gold: list[list[tuple[str, str]]] = field(default_factory=list)
    latencies_ms: list[float] = field(default_factory=list)
    input_chars: int = 0
    output_chars: int = 0
    errors: dict[str, int] = field(default_factory=dict)


@dataclass
class EmbeddingRun:
    model: str
    queries: int = 0
    dim: int = 0
    top1: float | None = None
    top3: float | None = None
    batch_ms: float = 0.0
    input_chars: int = 0
    error: str | None = None


def load_dev_rows(limit: int) -> list[dict[str, Any]]:
    with DEV_PATH.open(encoding="utf-8") as handle:
        rows = [json.loads(line) for line in handle if line.strip()]
    if any(row.get("split") != "dev" for row in rows):
        raise ValueError("tập dev chứa dòng không thuộc split dev")
    return rows[:limit] if limit > 0 else rows


def load_campaign_docs() -> dict[str, str]:
    """Văn bản mô tả từng campaign đã duyệt, dùng làm tài liệu cho tìm kiếm embedding."""
    campaigns = json.loads(CAMPAIGNS_PATH.read_text(encoding="utf-8"))
    docs: dict[str, str] = {}
    for campaign in campaigns:
        if campaign.get("status") != "approved":
            continue
        parts = [
            campaign["title"],
            campaign["summary"],
            *campaign.get("requested_actions", []),
            *campaign.get("psychological_tactics", []),
            *campaign.get("indicators", []),
        ]
        docs[campaign["id"]] = "\n".join(parts)
    return docs


def _image_bytes(row: dict[str, Any]) -> list[bytes]:
    images: list[bytes] = []
    for name in row.get("image_files", []):
        path = IMAGES_DIR / name
        if not path.is_file():
            raise FileNotFoundError(f"thiếu ảnh dev: {name}")
        images.append(path.read_bytes())
    return images


def _expected_scam(row: dict[str, Any]) -> bool:
    return row["expected_status"] in SCAM_STATUSES


async def run_generation(
    name: str,
    provider: Any,
    rows: list[dict[str, Any]],
    system: str,
    pause_seconds: float,
) -> GenerationRun:
    run = GenerationRun(name=name, rows_total=len(rows))
    for index, row in enumerate(rows):
        text = row.get("text") or None
        images = _image_bytes(row)
        run.input_chars += len(system) + len(text or "")
        expected_family = row["expected_scenario_family"]
        run.entity_gold.append(
            [
                (e["type"], e["value"])
                for e in row.get("expected_entities", [])
                if e["role"] == "suspect"
            ]
        )

        started = time.perf_counter()
        try:
            result = await provider.extract_json(
                system=system, text=text, images=images, schema=BenchExtraction
            )
        except ProviderError as exc:
            # Đầu ra sai schema và lỗi provider đều tính là sai.
            run.valid_flags.append(False)
            run.errors[type(exc).__name__] = run.errors.get(type(exc).__name__, 0) + 1
            run.scam_pairs.append((None, _expected_scam(row)))
            run.family_pairs.append((None, expected_family))
            run.entity_pred.append([])
        else:
            run.valid_flags.append(True)
            run.output_chars += len(result.model_dump_json())
            run.scam_pairs.append((result.is_scam, _expected_scam(row)))
            run.family_pairs.append((result.scenario_family.value, expected_family))
            run.entity_pred.append(
                [(e.type.value, e.value) for e in result.entities if e.role == "suspect"]
            )
        finally:
            run.latencies_ms.append((time.perf_counter() - started) * 1000)
        logger.info("%s: %d/%d xong", name, index + 1, len(rows))
        if pause_seconds > 0 and index + 1 < len(rows):
            await asyncio.sleep(pause_seconds)
    return run


async def run_embedding(
    model: str,
    api_key: str | None,
    campaign_docs: dict[str, str],
    queries: list[tuple[str, str]],
) -> EmbeddingRun:
    """Đo top-1 và top-3 của tin nhắn dev so với campaign đúng.

    `queries` là danh sách (văn bản dev, campaign_id đúng).
    Gọi hai lượt batch: một cho tài liệu campaign, một cho truy vấn.
    """
    run = EmbeddingRun(model=model, queries=len(queries))
    embedder = VoyageEmbedder(api_key=api_key, model_id=model, dim=DEFAULT_EMBEDDING_DIM)
    try:
        doc_ids = list(campaign_docs)
        doc_texts = [campaign_docs[doc_id] for doc_id in doc_ids]
        query_texts = [text for text, _ in queries]
        gold = [campaign_id for _, campaign_id in queries]
        run.input_chars = sum(len(t) for t in doc_texts) + sum(len(t) for t in query_texts)

        started = time.perf_counter()
        doc_vectors = await embedder.embed(doc_texts)
        query_vectors = await embedder.embed(query_texts)
        run.batch_ms = (time.perf_counter() - started) * 1000
        run.dim = len(doc_vectors[0])

        docs = dict(zip(doc_ids, doc_vectors, strict=True))
        rankings = [metrics.rank_by_cosine(vector, docs) for vector in query_vectors]
        run.top1 = metrics.topk_accuracy(rankings, gold, 1)
        run.top3 = metrics.topk_accuracy(rankings, gold, 3)
    except ProviderError as exc:
        run.error = type(exc).__name__
    finally:
        await embedder.aclose()
    return run


def parse_candidates(spec: str, settings: AIProviderSettings) -> list[tuple[str, str, str | None]]:
    """Trả danh sách (kind, nhãn, model_id). `kind` là `gemini`, `bedrock` hoặc `openrouter`."""
    candidates: list[tuple[str, str, str | None]] = []
    for raw in spec.split(","):
        item = raw.strip()
        if not item:
            continue
        kind, _, model = item.partition(":")
        if kind == "gemini":
            model_id = model or settings.GEMINI_MODEL_ID
            candidates.append(("gemini", f"gemini:{model_id}", model_id))
        elif kind == "bedrock":
            if model:
                raise ValueError(
                    "bedrock không nhận model id: model do biến môi trường của Lambda quyết định"
                )
            candidates.append(("bedrock", "bedrock (model theo cấu hình Lambda)", None))
        elif kind == "openrouter":
            model_id = model or settings.OPENROUTER_MODEL_ID
            candidates.append(("openrouter", f"openrouter:{model_id}", model_id))
        else:
            raise ValueError(
                f"ứng viên không hợp lệ: {item!r} (chỉ nhận gemini, bedrock hoặc openrouter)"
            )
    if not candidates:
        raise ValueError("cần ít nhất một ứng viên")
    return candidates


def build_provider(kind: str, model: str | None, settings: AIProviderSettings) -> Any:
    if kind == "openrouter":
        key = settings.OPENROUTER_API_KEY.get_secret_value() if settings.OPENROUTER_API_KEY else ""
        if not key or not model:
            raise ValueError("thiếu OPENROUTER_API_KEY hoặc model id")
        return OpenRouterProvider(api_key=key, model_id=model)
    if kind == "gemini":
        key = settings.GEMINI_API_KEY.get_secret_value() if settings.GEMINI_API_KEY else ""
        if not key or not model:
            raise ValueError("thiếu GEMINI_API_KEY hoặc model id")
        return GeminiProvider(api_key=key, model_id=model)
    secret = (
        settings.BEDROCK_PROXY_SECRET.get_secret_value() if settings.BEDROCK_PROXY_SECRET else ""
    )
    return BedrockProxyProvider(
        url=settings.BEDROCK_PROXY_URL,
        secret=secret,
        budget=BenchCallBudget(BEDROCK_CALL_LIMIT_PER_RUN),
        max_concurrency=1,
    )


def _fmt_rate(value: float | None) -> str:
    return "n/a" if value is None else f"{value * 100:.1f}%"


def _fmt_ms(value: float) -> str:
    return f"{value:.0f}"


def _openrouter_cost_text(run: GenerationRun, tokens_in: int, tokens_out: int) -> str:
    model_id = run.name.split(":", 1)[1]
    price = OPENROUTER_REFERENCE_PRICE.get(model_id)
    if price is None:
        return "chưa có đơn giá niêm yết"
    cost = (metrics.cost_usd(tokens_in, price[0]) or 0.0) + (
        metrics.cost_usd(tokens_out, price[1]) or 0.0
    )
    return f"giá niêm yết OpenRouter {cost:.4f} (không phải số đo)"


def generation_row(run: GenerationRun, kind: str) -> str:
    valid = metrics.json_valid_rate(run.valid_flags)
    scam = metrics.accuracy(run.scam_pairs)
    family = metrics.accuracy(run.family_pairs)
    pr = metrics.entity_precision_recall(run.entity_pred, run.entity_gold)
    p50 = metrics.percentile(run.latencies_ms, 50)
    p95 = metrics.percentile(run.latencies_ms, 95)
    tokens_in = metrics.estimate_tokens(run.input_chars, CHARS_PER_TOKEN)
    tokens_out = metrics.estimate_tokens(run.output_chars, CHARS_PER_TOKEN)
    if kind == "gemini":
        paid_in = metrics.cost_usd(tokens_in, GEMINI_PAID_REFERENCE_PRICE["input"]) or 0.0
        paid_out = metrics.cost_usd(tokens_out, GEMINI_PAID_REFERENCE_PRICE["output"]) or 0.0
        cost_text = f"0 (gói Free); trả phí tham chiếu {paid_in + paid_out:.4f}"
    else:
        cost_text = (
            _openrouter_cost_text(run, tokens_in, tokens_out)
            if kind == "openrouter"
            else "chưa kiểm được đơn giá"
        )
    errors = ", ".join(f"{k}={v}" for k, v in sorted(run.errors.items())) or "không"
    return (
        f"| {run.name} | {run.rows_total} | {_fmt_rate(valid)} | {_fmt_rate(scam)} "
        f"| {_fmt_rate(family)} | {_fmt_rate(pr.precision)} | {_fmt_rate(pr.recall)} "
        f"| {_fmt_ms(p50)} | {_fmt_ms(p95)} | {errors} "
        f"| {tokens_in} / {tokens_out} | {cost_text} |"
    )


def embedding_row(run: EmbeddingRun) -> str:
    if run.error is not None:
        return f"| {run.model} | n/a | n/a | n/a | {run.queries} | n/a | lỗi: {run.error} |"
    tokens = metrics.estimate_tokens(run.input_chars, CHARS_PER_TOKEN)
    cost = metrics.cost_usd(tokens, VOYAGE_PRICE[run.model]) or 0.0
    return (
        f"| {run.model} | {run.dim} | {_fmt_rate(run.top1)} | {_fmt_rate(run.top3)} "
        f"| {run.queries} | {_fmt_ms(run.batch_ms)} (2 lượt batch) | {cost:.6f} |"
    )


def render_report(
    *,
    date_text: str,
    generation: list[tuple[str, GenerationRun]],
    embeddings: list[EmbeddingRun],
    dev_count: int,
) -> str:
    gen_lines = [generation_row(run, kind) for kind, run in generation]
    emb_lines = [embedding_row(run) for run in embeddings]
    return "\n".join(
        [
            f"# Benchmark B-06 ({date_text})",
            "",
            "Dữ liệu: tập `dev` (dữ liệu giả lập, `data/sample/eval/dev/dev.jsonl`), "
            f"{dev_count} mẫu. Tập `test` không dùng.",
            f"Prompt: `{PROMPT_VERSION}` (`eval/prompts/bench_extract_v1.md`).",
            "Người chạy: agent Kiro trên máy Bro, qua `eval/benchmark.py`.",
            "",
            "## 1. Sinh nội dung (trích JSON, phân loại, thực thể)",
            "",
            "| Ứng viên | Mẫu | JSON hợp lệ (lượt đầu) | Đúng scam/không | Đúng scenario_family "
            "| Entity suspect P | Entity suspect R | p50 (ms) | p95 (ms) | Lỗi "
            "| Token vào / ra (ước tính) | Chi phí (USD, ước tính) |",
            "|---|---|---|---|---|---|---|---|---|---|---|---|",
            *gen_lines,
            "",
            "## 2. Embedding (tìm campaign đúng, chỉ văn bản dev)",
            "",
            "| Model | Chiều (thực tế) | Top-1 | Top-3 | Số truy vấn "
            "| Thời gian batch (ms) | Chi phí (USD, ước tính) |",
            "|---|---|---|---|---|---|---|",
            *emb_lines,
            "",
            "## 3. Phương pháp và giới hạn",
            "",
            "- Nhãn scam lấy từ `expected_status`: `known_campaign`, `known_campaign_variant`, "
            "`novel_candidate` là scam. Các trạng thái còn lại là không scam.",
            "- Đầu ra sai schema tính là sai ở mọi độ chính xác. "
            "Entity P/R tính trên thực thể `role=suspect`.",
            "- p50/p95 đo từng lượt gọi, gồm cả backoff nội bộ của provider. "
            "Provider không trả số lần throttle, nên bảng không có số đầy đủ. "
            "Lượt bị 429 cuối cùng vẫn thấy ở cột Lỗi.",
            "- Token là ước lượng từ số ký tự (3 ký tự/token), không phải số đo từ API. "
            "Không tính token ảnh.",
            "- Gemini chạy gói Free: chi phí thật bằng 0. Cột chi phí là giá trả phí tham chiếu.",
            "- Bedrock: đơn giá Nova Lite chưa kiểm được, nên không tính chi phí.",
            "- OpenRouter: chi phí là giá niêm yết tham chiếu, không phải chi phí thật. "
            "Mỗi endpoint có giá riêng.",
            "- Embedding gửi văn bản không có input_type (Voyage mặc định). "
            "Chưa thử query/document riêng.",
            "",
        ]
    )


async def main_async(args: argparse.Namespace) -> int:
    env_file = Path(args.env_file) if args.env_file else BACKEND_DIR / ".env"
    settings = AIProviderSettings(_env_file=env_file)
    rows = load_dev_rows(args.limit)
    system = PROMPT_PATH.read_text(encoding="utf-8")
    candidates = parse_candidates(args.candidates, settings)

    generation: list[tuple[str, GenerationRun]] = []
    report_date = datetime.now(timezone(timedelta(hours=7))).strftime("%Y-%m-%d")
    report_path = (
        Path(args.output)
        if args.output
        else RESULTS_DIR / f"benchmark_{report_date.replace('-', '')}.md"
    )
    for kind, label, model in candidates:
        provider = build_provider(kind, model, settings)
        try:
            logger.info("bắt đầu ứng viên %s", label)
            run = await run_generation(label, provider, rows, system, args.pause_seconds)
        finally:
            close = getattr(provider, "aclose", None)
            if close is not None:
                await close()
        generation.append((kind, run))
        # Ghi báo cáo tạm sau mỗi ứng viên, để một lần bị ngắt không mất số liệu đã có.
        partial = render_report(
            date_text=report_date,
            generation=generation,
            embeddings=[],
            dev_count=len(rows),
        )
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(partial, encoding="utf-8")
        logger.info("đã ghi báo cáo tạm %s (%d ứng viên)", report_path, len(generation))

    embeddings: list[EmbeddingRun] = []
    embed_models = [m.strip() for m in args.embed_models.split(",") if m.strip()]
    if embed_models:
        campaign_docs = load_campaign_docs()
        queries = [
            (row["text"], row["expected_campaign_id"])
            for row in rows
            if row.get("text") and row.get("expected_campaign_id")
        ]
        api_key = settings.VOYAGE_API_KEY.get_secret_value() if settings.VOYAGE_API_KEY else None
        for model in embed_models:
            if model not in VOYAGE_PRICE:
                raise ValueError(f"chưa có đơn giá cho model embedding {model!r}")
            embeddings.append(await run_embedding(model, api_key, campaign_docs, queries))

    date_text = datetime.now(timezone(timedelta(hours=7))).strftime("%Y-%m-%d")
    report = render_report(
        date_text=date_text,
        generation=generation,
        embeddings=embeddings,
        dev_count=len(rows),
    )
    output = (
        Path(args.output)
        if args.output
        else RESULTS_DIR / f"benchmark_{date_text.replace('-', '')}.md"
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(report, encoding="utf-8")
    logger.info("đã ghi %s", output)
    print(report)
    return 0


def main(argv: list[str] | None = None) -> int:
    # Console Windows có thể dùng cp1252. Ép UTF-8 trước khi in tiếng Việt (kể cả --help).
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Benchmark B-06 trên tập dev (chạy tay).")
    parser.add_argument(
        "--candidates",
        required=True,
        help="Danh sách: openrouter[:model_id], gemini[:model_id] hoặc bedrock.",
    )
    parser.add_argument(
        "--embed-models",
        default="voyage-4-lite,voyage-4",
        help="Model Voyage cần đo. Để trống để bỏ qua embedding.",
    )
    parser.add_argument("--limit", type=int, default=0, help="Số mẫu dev đầu tiên (0 là tất cả).")
    parser.add_argument(
        "--pause-seconds",
        type=float,
        default=4.0,
        help="Nghỉ giữa các lượt gọi sinh nội dung, để tránh giới hạn RPM của Gemini Free.",
    )
    parser.add_argument("--output", default="", help="Đường dẫn file kết quả .md.")
    parser.add_argument(
        "--env-file", default="", help="File .env. Mặc định backend/.env."
    )
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", stream=sys.stdout)
    return asyncio.run(main_async(args))


if __name__ == "__main__":
    raise SystemExit(main())
