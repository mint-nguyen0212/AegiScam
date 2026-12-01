"""Chạy pipeline thật v1 (B-08) trên tập dev và ghi kết quả tổng hợp.

Chạy tay, không chạy trong CI. Cần `OPENROUTER_API_KEY` trong `backend/.env` (hoặc biến môi
trường). Ví dụ (cwd là thư mục gốc repo):
    python eval/run_eval.py --split dev

Quy tắc:
- Chỉ nhận `dev`. Tập `test` chỉ dùng ở B-13, không dùng để chọn cấu hình (kiro.md §17).
- Đi qua đúng đường production: `RealPipeline`, `ProviderRouter` (retry theo D4, dự phòng khi
  throttle hoặc timeout), OpenRouter với chính sách ZDR. Không dùng embedding.
- Thực thể được tra trong `blocklist_entities.sample.json` (cùng logic với `PgEntityLookup`).
- Không in và không ghi nội dung mẫu, đầu vào hay đầu ra. File kết quả chỉ có số liệu tổng hợp.
- Chỉ số JSON lượt đầu được đo bằng cách ghi lại từng lượt gọi provider. Lượt retry không tính.
"""

from __future__ import annotations

import argparse

# Các import app.* nằm sau sys.path.insert để script chạy được từ thư mục gốc repo.
# ruff: noqa: E402
import asyncio
import importlib.util
import json
import sys
import time
import uuid
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = REPO_ROOT / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.ai.pipeline import RealPipeline
from app.ai.providers.base import GenerationProvider, sniff_image_mime
from app.ai.providers.config import AIProviderSettings
from app.ai.providers.errors import (
    ProviderBadOutput,
    ProviderConfigError,
    ProviderError,
)
from app.ai.providers.router import ProviderRouter, make_generation_provider
from app.ai.providers.voyage import DEFAULT_EMBEDDING_DIM
from app.schemas.ai_enums import BlocklistStatus, EntityType, EvidenceKind
from app.schemas.analysis import (
    AnalysisResult,
    EvidenceInput,
    ModelInfo,
    ReportInput,
)
from app.services.entity_lookup import PgEntityLookup
from app.services.normalizers import normalize_entity

DEV_PATH = REPO_ROOT / "data" / "sample" / "eval" / "dev" / "dev.jsonl"
IMAGES_DIR = REPO_ROOT / "data" / "sample" / "images"
BLOCKLIST_PATH = REPO_ROOT / "data" / "sample" / "campaigns" / "blocklist_entities.sample.json"
RESULTS_DIR = REPO_ROOT / "eval" / "results"
GMT7 = timezone(timedelta(hours=7))

SCAM_STATUSES = frozenset({"known_campaign", "known_campaign_variant", "novel_candidate"})
JSON_GATE = 0.95
BAD_OUTPUT_FLAG = "extraction_failed"


def _load_metrics() -> ModuleType:
    path = REPO_ROOT / "eval" / "metrics.py"
    spec = importlib.util.spec_from_file_location("aegis_eval_metrics", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"không nạp được {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


metrics = _load_metrics()


class _AttemptRecorder:
    """Bọc provider sinh nội dung. Ghi kết quả từng lượt gọi để đo JSON đúng ngay lượt đầu."""

    def __init__(self, inner: GenerationProvider, log: list[str]) -> None:
        self._inner = inner
        self._log = log
        self.name = inner.name

    async def extract_json(self, **kwargs: Any) -> Any:

        try:
            result = await self._inner.extract_json(**kwargs)
        except ProviderBadOutput:
            self._log.append("bad_output")
            raise
        except ProviderError as exc:
            self._log.append(type(exc).__name__)
            raise
        self._log.append("ok")
        return result

    async def chat(self, *, system: str, messages: list[Any]) -> str:
        return await self._inner.chat(system=system, messages=messages)

    async def aclose(self) -> None:
        close = getattr(self._inner, "aclose", None)
        if close is not None:
            await close()


class _NoEmbedder:
    """Eval không dùng embedding. Router cần thuộc tính model và số chiều."""

    embedding_model = "not-used-in-b08"
    embedding_dim = DEFAULT_EMBEDDING_DIM

    async def embed(self, texts: list[str]) -> list[list[float]]:
        raise ProviderError("eval B-08 không dùng embedding")


class _FileBlocklist:
    """Blocklist mẫu trong bộ nhớ, cùng hình dạng với `BlocklistReader`. Không cần DB."""

    def __init__(self, path: Path) -> None:
        rows = json.loads(path.read_text(encoding="utf-8"))
        self._records: dict[tuple[EntityType, str], SimpleNamespace] = {}
        for row in rows:
            key = normalize_entity(EntityType(row["type"]), row["value"])
            status = BlocklistStatus(row["status"])
            self._records[key] = SimpleNamespace(status=status, campaign_id=row.get("campaign_id"))

    async def find_many(self, keys: Any) -> dict[Any, Any]:
        return {key: self._records[key] for key in keys if key in self._records}


@dataclass
class RowOutcome:
    sample_id: str
    expected_status: str
    expected_family: str
    expected_suspects: list[tuple[str, str]]
    result: AnalysisResult | None = None
    error: str | None = None
    attempts: list[str] = field(default_factory=list)
    latency_ms: float = 0.0

    @property
    def model_called(self) -> bool:
        return bool(self.attempts)

    @property
    def first_attempt_ok(self) -> bool:
        return bool(self.attempts) and self.attempts[0] == "ok"

    @property
    def extraction_failed(self) -> bool:
        return self.result is None or BAD_OUTPUT_FLAG in self.result.flags


def load_dev_rows(limit: int) -> list[dict[str, Any]]:
    with DEV_PATH.open(encoding="utf-8") as handle:
        rows = [json.loads(line) for line in handle if line.strip()]
    if any(row.get("split") != "dev" for row in rows):
        raise ValueError("tập dev chứa dòng không thuộc split dev")
    return rows[:limit] if limit > 0 else rows


def report_from_row(row: dict[str, Any]) -> ReportInput:
    sample_id = row["sample_id"]
    text = row.get("text") or None
    evidences: list[EvidenceInput] = []
    if text is not None:
        evidences.append(
            EvidenceInput(
                evidence_id=f"{sample_id}-text",
                kind=EvidenceKind.TEXT,
                order=0,
                text=text,
            )
        )
    for index, name in enumerate(row.get("image_files", [])):
        path = IMAGES_DIR / name
        if not path.is_file():
            raise FileNotFoundError(f"thiếu ảnh dev: {name}")
        data = path.read_bytes()
        evidences.append(
            EvidenceInput(
                evidence_id=f"{sample_id}-img-{index}",
                kind=EvidenceKind.IMAGE,
                order=len(evidences),
                data=data,
                mime=sniff_image_mime(data),
            )
        )
    return ReportInput(report_id=str(uuid.uuid4()), text=text, evidences=evidences)


def expected_suspects(row: dict[str, Any]) -> list[tuple[str, str]]:
    return [
        (entity["type"], entity["value"])
        for entity in row.get("expected_entities", [])
        if entity["role"] == "suspect"
    ]


async def run_rows(
    pipeline: RealPipeline, rows: list[dict[str, Any]], log: list[str]
) -> list[RowOutcome]:
    outcomes: list[RowOutcome] = []
    for index, row in enumerate(rows, start=1):
        outcome = RowOutcome(
            sample_id=row["sample_id"],
            expected_status=row["expected_status"],
            expected_family=row["expected_scenario_family"],
            expected_suspects=expected_suspects(row),
        )
        log.clear()
        started = time.perf_counter()
        try:
            outcome.result = await pipeline.run(report_from_row(row))
        except ProviderError as exc:
            outcome.error = type(exc).__name__
        except Exception as exc:  # Lỗi lạ được ghi tên loại, không ghi nội dung.
            outcome.error = f"pipeline:{type(exc).__name__}"
        outcome.latency_ms = (time.perf_counter() - started) * 1000
        outcome.attempts = list(log)
        outcomes.append(outcome)
        print(f"{index}/{len(rows)} xong", flush=True)
    return outcomes


def _rate(value: float | None) -> str:
    return "n/a" if value is None else f"{value * 100:.1f}%"


def summarize(outcomes: list[RowOutcome]) -> dict[str, Any]:
    called = [o for o in outcomes if o.model_called]
    scam_pairs = []
    family_pairs = []
    entity_pred: list[list[tuple[str, str]]] = []
    entity_gold: list[list[tuple[str, str]]] = []
    statuses: Counter[str] = Counter()
    flags: Counter[str] = Counter()
    errors: Counter[str] = Counter()
    # Chỉ đếm nhãn (không có nội dung): (nhãn kỳ vọng, nhãn dự đoán) → số mẫu.
    confusion: Counter[tuple[str, str]] = Counter()
    for outcome in outcomes:
        expected_scam = outcome.expected_status in SCAM_STATUSES
        entity_gold.append(outcome.expected_suspects)
        if outcome.result is None:
            scam_pairs.append((None, expected_scam))
            family_pairs.append((None, outcome.expected_family))
            entity_pred.append([])
            errors[outcome.error or "unknown"] += 1
            confusion[(outcome.expected_family, "lỗi")] += 1
            continue
        result = outcome.result
        statuses[result.analysis_status.value] += 1
        for flag in result.flags:
            flags[flag] += 1
        scam_pairs.append((result.analysis_status.value != "insufficient_evidence", expected_scam))
        family_pairs.append((result.scenario_family.value, outcome.expected_family))
        confusion[(outcome.expected_family, result.scenario_family.value)] += 1
        entity_pred.append([(e.type.value, e.normalized_value) for e in result.entities])

    latencies = [o.latency_ms for o in outcomes]
    pr = metrics.entity_precision_recall(entity_pred, entity_gold)
    return {
        "rows": len(outcomes),
        "called": len(called),
        "json_first": metrics.json_valid_rate([o.first_attempt_ok for o in called])
        if called
        else None,
        "json_final": metrics.json_valid_rate([not o.extraction_failed for o in called])
        if called
        else None,
        "scam_accuracy": metrics.accuracy(scam_pairs),
        "family_accuracy": metrics.accuracy(family_pairs),
        "entity_precision": pr.precision,
        "entity_recall": pr.recall,
        "entity_counts": {"tp": pr.tp, "fp": pr.fp, "fn": pr.fn},
        "p50": metrics.percentile(latencies, 50),
        "p95": metrics.percentile(latencies, 95),
        "statuses": statuses,
        "flags": flags,
        "errors": errors,
        "confusion": confusion,
    }


def render(
    *,
    date_text: str,
    split: str,
    summary: dict[str, Any],
    primary: str,
    fallback: str,
) -> str:
    gate = "PASS" if (summary["json_first"] or 0) >= JSON_GATE else "FAIL"
    status_lines = [
        f"| {name} | {count} |" for name, count in sorted(summary["statuses"].items())
    ] or ["| (không có) | 0 |"]
    flag_lines = [f"| {name} | {count} |" for name, count in sorted(summary["flags"].items())] or [
        "| (không có) | 0 |"
    ]
    error_text = ", ".join(f"{k}={v}" for k, v in sorted(summary["errors"].items())) or "không"
    confusion_lines = [
        f"| {expected} | {predicted} | {count} |"
        for (expected, predicted), count in sorted(
            summary["confusion"].items(), key=lambda item: (item[0][0], -item[1], item[0][1])
        )
    ]
    counts = summary["entity_counts"]
    json_first = summary["json_first"]
    json_final = summary["json_final"]
    return "\n".join(
        [
            f"# Eval B-08 ({date_text})",
            "",
            f"Dữ liệu: tập `{split}` (dữ liệu giả lập, `data/sample/eval/dev/dev.jsonl`), "
            f"{summary['rows']} mẫu. Tập `test` không dùng.",
            f"Pipeline: `RealPipeline`. Provider chính: `{primary}`. Dự phòng: `{fallback}`. "
            "Mọi request bật ZDR và `data_collection=deny`.",
            "Người chạy: `eval/run_eval.py` qua đường production (ProviderRouter, retry theo D4).",
            "",
            "## 1. Chỉ số",
            "",
            "| Chỉ số | Giá trị | Ghi chú |",
            "|---|---|---|",
            f"| JSON đúng schema ở lượt gọi đầu | {_rate(json_first)} "
            f"({summary['called']} mẫu có gọi mô hình) | Cổng D4/B-08: ≥ 95%. Kết quả: {gate} |",
            f"| JSON hợp lệ sau thử lại (router) | {_rate(json_final)} | "
            "Không tính mẫu không gọi mô hình |",
            f"| Đúng scam / không scam | {_rate(summary['scam_accuracy'])} | "
            "Scam = trạng thái khác `insufficient_evidence` (B-08 chỉ có novel_candidate) |",
            f"| Đúng scenario_family | {_rate(summary['family_accuracy'])} | |",
            f"| Entity suspect precision | {_rate(summary['entity_precision'])} | "
            f"tp={counts['tp']}, fp={counts['fp']} |",
            f"| Entity suspect recall | {_rate(summary['entity_recall'])} | fn={counts['fn']} |",
            f"| Lỗi (không có kết quả) | {error_text} | |",
            f"| Độ trễ p50 / p95 (ms) | {summary['p50']:.0f} / {summary['p95']:.0f} | "
            "Gồm cả retry và backoff của router |",
            "",
            "## 2. Phân bố trạng thái",
            "",
            "| analysis_status | Số mẫu |",
            "|---|---|",
            *status_lines,
            "",
            "## 3. Cờ (flags)",
            "",
            "| Cờ | Số mẫu |",
            "|---|---|",
            *flag_lines,
            "",
            "## 4. Nhầm lẫn scenario_family (nhãn kỳ vọng → nhãn dự đoán)",
            "",
            "| Nhãn kỳ vọng | Nhãn dự đoán | Số mẫu |",
            "|---|---|---|",
            *confusion_lines,
            "",
            "## 5. Phương pháp và giới hạn",
            "",
            "- Chưa đo độ chính xác theo `known_campaign`. Đối chiếu với campaign đã duyệt là "
            "B-09. Các mẫu `known_campaign` trong dev được chấm là scam nếu pipeline báo "
            "`novel_candidate`.",
            "- Chi phí không đo: provider không trả số token trong phản hồi mà pipeline sử dụng.",
            "- Entity suspect được so sánh sau chuẩn hóa (T-06). Giá trị `other` không được tính.",
            "- Số liệu là tổng hợp. Không có nội dung mẫu, ảnh hay đầu ra trong file này.",
            "",
        ]
    )


async def main_async(args: argparse.Namespace) -> int:
    env_file = Path(args.env_file) if args.env_file else BACKEND_DIR / ".env"
    settings = AIProviderSettings(
        _env_file=env_file,
        AI_PROVIDER="openrouter",
        AI_FALLBACK_PROVIDER="openrouter",
    )
    log: list[str] = []
    try:
        primary = _AttemptRecorder(make_generation_provider("openrouter", settings), log)
        fallback = _AttemptRecorder(
            make_generation_provider(
                "openrouter",
                settings,
                openrouter_model_id=settings.OPENROUTER_FALLBACK_MODEL_ID,
            ),
            log,
        )
    except ProviderConfigError as exc:
        print(f"Không chạy được: {exc}. Kiểm tra backend/.env.")
        return 1

    router = ProviderRouter(primary=primary, fallback=fallback, embedder=_NoEmbedder())
    pipeline = RealPipeline(
        provider=router,
        entity_lookup=PgEntityLookup(_FileBlocklist(BLOCKLIST_PATH)),
        model_info=ModelInfo(
            provider="openrouter",
            model_id=settings.OPENROUTER_MODEL_ID,
            mode="real",
            is_stub=False,
        ),
    )
    rows = load_dev_rows(args.limit)
    try:
        outcomes = await run_rows(pipeline, rows, log)
    finally:
        await primary.aclose()
        await fallback.aclose()

    summary = summarize(outcomes)
    now = datetime.now(GMT7)
    report = render(
        date_text=now.strftime("%Y-%m-%d %H:%M"),
        split=args.split,
        summary=summary,
        primary=f"openrouter:{settings.OPENROUTER_MODEL_ID}",
        fallback=f"openrouter:{settings.OPENROUTER_FALLBACK_MODEL_ID}",
    )
    output = (
        Path(args.output)
        if args.output
        else RESULTS_DIR / f"eval_{now.strftime('%Y%m%d')}_{args.split}.md"
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(report, encoding="utf-8")
    print(report)
    print(f"Đã ghi {output}")
    return 0


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Eval pipeline thật B-08 (chạy tay).")
    parser.add_argument("--split", choices=["dev"], default="dev")
    parser.add_argument("--limit", type=int, default=0, help="Số mẫu đầu tiên (0 là tất cả).")
    parser.add_argument("--env-file", default="", help="File .env. Mặc định backend/.env.")
    parser.add_argument("--output", default="", help="Đường dẫn file kết quả .md.")
    args = parser.parse_args(argv)
    return asyncio.run(main_async(args))


if __name__ == "__main__":
    raise SystemExit(main())
