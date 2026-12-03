"""Chạy pipeline thật (B-08, B-09) trên tập dev và ghi kết quả tổng hợp.

Chạy tay, không chạy trong CI. Cần `OPENROUTER_API_KEY` và `VOYAGE_API_KEY` trong `backend/.env`
(hoặc biến môi trường). Ví dụ, cwd là thư mục gốc repo:
    python eval/run_eval.py --split dev --env-file "<đường dẫn backend/.env>"

Quy tắc:
- `--split dev` dùng để chọn và hiệu chỉnh cấu hình. `--split test` chỉ chạy MỘT LẦN cho kết quả
  cuối (B-13): luôn chạy đủ cả tập, ghi `eval/results/final_test.md` và từ chối chạy nếu file
  đã tồn tại.
  Không tinh chỉnh bất cứ thứ gì dựa trên kết quả `test` (kiro.md §17).
- Đi qua đúng đường production: `RealPipeline`, `ProviderRouter` (retry theo D4, dự phòng khi
  throttle hoặc timeout), OpenRouter với ZDR, Voyage cho embedding, và campaign đã duyệt nạp từ
  `backend/sql/seeds/campaigns_seed.json` qua `InMemoryCampaignRepository`.
- Thực thể được tra trong `blocklist_entities.sample.json` (cùng logic với `PgEntityLookup`).
- Không in và không ghi nội dung mẫu, đầu vào hay đầu ra. File kết quả chỉ có số liệu tổng hợp.
- Chỉ số JSON lượt đầu được đo bằng cách ghi lại từng lượt gọi provider. Lượt retry không tính.
"""

from __future__ import annotations

# Các import app.* nằm sau sys.path.insert để script chạy được từ thư mục gốc repo.
# ruff: noqa: E402
import argparse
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

from app.ai.matching.repository_memory import InMemoryCampaignRepository
from app.ai.pipeline import RealPipeline
from app.ai.providers.base import GenerationProvider, sniff_image_mime
from app.ai.providers.config import AIProviderSettings
from app.ai.providers.errors import (
    ProviderBadOutput,
    ProviderConfigError,
    ProviderError,
)
from app.ai.providers.router import ProviderRouter, make_generation_provider
from app.ai.providers.voyage import VoyageEmbedder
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
TEST_PATH = REPO_ROOT / "data" / "sample" / "eval" / "test" / "test.jsonl"
FINAL_TEST_PATH = REPO_ROOT / "eval" / "results" / "final_test.md"
IMAGES_DIR = REPO_ROOT / "data" / "sample" / "images"
BLOCKLIST_PATH = REPO_ROOT / "data" / "sample" / "campaigns" / "blocklist_entities.sample.json"
SEED_PATH = REPO_ROOT / "backend" / "sql" / "seeds" / "campaigns_seed.json"
RESULTS_DIR = REPO_ROOT / "eval" / "results"
GMT7 = timezone(timedelta(hours=7))

SCAM_STATUSES = frozenset({"known_campaign", "known_campaign_variant", "novel_candidate"})
KNOWN_STATUSES = frozenset({"known_campaign", "known_campaign_variant"})
JSON_GATE = 0.95
BAD_OUTPUT_FLAG = "extraction_failed"
MATCHING_UNAVAILABLE_FLAG = "matching_unavailable"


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
class EvalRig:
    """Pipeline thật đã dựng, kèm log lượt gọi và các tài nguyên cần đóng."""

    pipeline: RealPipeline
    log: list[str]
    primary: _AttemptRecorder
    fallback: _AttemptRecorder
    embedder: VoyageEmbedder
    model_label: str
    fallback_label: str
    campaign_count: int
    stored_model: str
    stored_dim: int

    async def close(self) -> None:
        await self.primary.aclose()
        await self.fallback.aclose()
        await self.embedder.aclose()


def build_rig(settings: AIProviderSettings, log: list[str]) -> EvalRig:
    """Dựng pipeline giống production. Lỗi cấu hình được ném ngay, không đợi lúc gọi."""
    primary = _AttemptRecorder(make_generation_provider("openrouter", settings), log)
    fallback = _AttemptRecorder(
        make_generation_provider(
            "openrouter",
            settings,
            openrouter_model_id=settings.OPENROUTER_FALLBACK_MODEL_ID,
        ),
        log,
    )
    if settings.VOYAGE_API_KEY is None or not settings.VOYAGE_API_KEY.get_secret_value():
        raise ProviderConfigError("Thiếu VOYAGE_API_KEY (cần cho đối chiếu campaign)")
    embedder = VoyageEmbedder(
        api_key=settings.VOYAGE_API_KEY.get_secret_value(),
        model_id=settings.VOYAGE_MODEL_ID,
    )
    router = ProviderRouter(primary=primary, fallback=fallback, embedder=embedder)
    repository = InMemoryCampaignRepository.from_seed(SEED_PATH)
    pipeline = RealPipeline(
        provider=router,
        entity_lookup=PgEntityLookup(_FileBlocklist(BLOCKLIST_PATH)),
        model_info=ModelInfo(
            provider="openrouter",
            model_id=settings.OPENROUTER_MODEL_ID,
            mode="real",
            is_stub=False,
        ),
        campaigns=repository,
    )
    return EvalRig(
        pipeline=pipeline,
        log=log,
        primary=primary,
        fallback=fallback,
        embedder=embedder,
        model_label=f"openrouter:{settings.OPENROUTER_MODEL_ID}",
        fallback_label=f"openrouter:{settings.OPENROUTER_FALLBACK_MODEL_ID}",
        campaign_count=len(repository),
        stored_model=repository.embedding_model,
        stored_dim=repository.embedding_dim,
    )


@dataclass
class RowOutcome:
    sample_id: str
    group: str
    expected_status: str
    expected_family: str
    expected_campaign: str | None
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

    @property
    def status_correct(self) -> bool:
        return self.result is not None and self.result.analysis_status.value == self.expected_status

    @property
    def campaign_correct(self) -> bool | None:
        """Chỉ tính với mẫu kỳ vọng known/variant. Đúng khi campaign khớp đầu tiên là mã kỳ vọng."""
        if self.expected_status not in KNOWN_STATUSES:
            return None
        if self.result is None or not self.result.matched_campaigns:
            return False
        return self.result.matched_campaigns[0].campaign_id == self.expected_campaign


def split_path(split: str) -> Path:
    return TEST_PATH if split == "test" else DEV_PATH


def load_rows(split: str, limit: int) -> list[dict[str, Any]]:
    with split_path(split).open(encoding="utf-8") as handle:
        rows = [json.loads(line) for line in handle if line.strip()]
    if any(row.get("split") != split for row in rows):
        raise ValueError(f"tập {split} chứa dòng không thuộc split {split}")
    return rows[:limit] if limit > 0 else rows


def load_dev_rows(limit: int) -> list[dict[str, Any]]:
    return load_rows("dev", limit)


def check_final_run_allowed(args: argparse.Namespace) -> str | None:
    """Trả về lý do từ chối nếu lần chạy `test` vi phạm quy tắc "một lần duy nhất"."""
    if args.split != "test":
        return None
    if args.limit:
        return "Tập test luôn chạy đủ cả tập, không dùng --limit."
    if FINAL_TEST_PATH.exists():
        return f"{FINAL_TEST_PATH.name} đã tồn tại. Tập test chỉ chạy một lần, không chạy lại."
    if args.output and Path(args.output).resolve() != FINAL_TEST_PATH.resolve():
        return "Kết quả của tập test chỉ được ghi vào eval/results/final_test.md."
    return None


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
            group=row["group"],
            expected_status=row["expected_status"],
            expected_family=row["expected_scenario_family"],
            expected_campaign=row.get("expected_campaign_id") or None,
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
    confusion: Counter[tuple[str, str]] = Counter()
    group_totals: Counter[str] = Counter()
    group_correct: Counter[str] = Counter()
    campaign_checks: list[bool] = []
    status_pairs: list[tuple[object, object]] = []
    for outcome in outcomes:
        expected_scam = outcome.expected_status in SCAM_STATUSES
        entity_gold.append(outcome.expected_suspects)
        group_totals[outcome.group] += 1
        if outcome.result is None:
            scam_pairs.append((None, expected_scam))
            family_pairs.append((None, outcome.expected_family))
            status_pairs.append((None, outcome.expected_status))
            entity_pred.append([])
            errors[outcome.error or "unknown"] += 1
            confusion[(outcome.expected_family, "lỗi")] += 1
            continue
        result = outcome.result
        statuses[result.analysis_status.value] += 1
        for flag in result.flags:
            flags[flag] += 1
        if outcome.status_correct:
            group_correct[outcome.group] += 1
        status_pairs.append((result.analysis_status.value, outcome.expected_status))
        if outcome.campaign_correct is not None:
            campaign_checks.append(outcome.campaign_correct)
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
        "status_accuracy": metrics.accuracy(status_pairs),
        "family_accuracy": metrics.accuracy(family_pairs),
        "campaign_checks": len(campaign_checks),
        "campaign_accuracy": (sum(campaign_checks) / len(campaign_checks))
        if campaign_checks
        else None,
        "group_totals": group_totals,
        "group_correct": group_correct,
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
    rig: EvalRig,
) -> str:
    gate = "PASS" if (summary["json_first"] or 0) >= JSON_GATE else "FAIL"
    status_lines = [
        f"| {name} | {count} |" for name, count in sorted(summary["statuses"].items())
    ] or ["| (không có) | 0 |"]
    flag_lines = [f"| {name} | {count} |" for name, count in sorted(summary["flags"].items())] or [
        "| (không có) | 0 |"
    ]
    group_lines = [
        f"| {group} | {summary['group_totals'][group]} | {summary['group_correct'][group]} | "
        f"{_rate(summary['group_correct'][group] / summary['group_totals'][group])} |"
        for group in sorted(summary["group_totals"])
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
    matching_note = (
        f"Chiến dịch đã duyệt: {rig.campaign_count}. Mô hình embedding đã lưu: "
        f"{rig.stored_model}, {rig.stored_dim} chiều."
    )
    return "\n".join(
        [
            f"# Eval {'cuối (B-13)' if split == 'test' else 'B-09'} ({date_text})",
            "",
            f"Dữ liệu: tập `{split}` (dữ liệu giả lập, "
            f"`data/sample/eval/{split}/{split}.jsonl`), {summary['rows']} mẫu. "
            + (
                "Chạy một lần duy nhất, không tinh chỉnh sau khi xem kết quả."
                if split == "test"
                else "Tập `test` không dùng để chọn ngưỡng."
            ),
            f"Pipeline: `RealPipeline` có đối chiếu campaign. Provider chính: `{rig.model_label}`. "
            f"Dự phòng: `{rig.fallback_label}`. Mọi request bật ZDR và `data_collection=deny`.",
            f"Embedding: Voyage (`{rig.stored_model}`). {matching_note}",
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
            f"| Đúng analysis_status (tất cả mẫu) | {_rate(summary['status_accuracy'])} | "
            "So với nhãn kỳ vọng đầy đủ |",
            f"| Đúng scam / không scam | {_rate(summary['scam_accuracy'])} | "
            "Scam = trạng thái khác `insufficient_evidence` |",
            f"| Đúng campaign (mẫu known và variant) | {_rate(summary['campaign_accuracy'])} | "
            f"Trên {summary['campaign_checks']} mẫu. Campaign khớp đầu tiên là mã kỳ vọng |",
            f"| Đúng scenario_family | {_rate(summary['family_accuracy'])} | |",
            f"| Entity suspect precision | {_rate(summary['entity_precision'])} | "
            f"tp={counts['tp']}, fp={counts['fp']} |",
            f"| Entity suspect recall | {_rate(summary['entity_recall'])} | fn={counts['fn']} |",
            f"| Lỗi (không có kết quả) | {error_text} | |",
            f"| Độ trễ p50 / p95 (ms) | {summary['p50']:.0f} / {summary['p95']:.0f} | "
            "Gồm cả retry, backoff và đối chiếu |",
            "",
            "## 2. Độ chính xác analysis_status theo nhóm",
            "",
            "| Nhóm | Số mẫu | Đúng | Tỉ lệ |",
            "|---|---|---|---|",
            *group_lines,
            "",
            "## 3. Phân bố trạng thái",
            "",
            "| analysis_status | Số mẫu |",
            "|---|---|",
            *status_lines,
            "",
            "## 4. Cờ (flags)",
            "",
            "| Cờ | Số mẫu |",
            "|---|---|",
            *flag_lines,
            "",
            "## 5. Nhầm lẫn scenario_family (nhãn kỳ vọng → nhãn dự đoán)",
            "",
            "| Nhãn kỳ vọng | Nhãn dự đoán | Số mẫu |",
            "|---|---|---|",
            *confusion_lines,
            "",
            "## 6. Phương pháp và giới hạn",
            "",
            (
                "- Ngưỡng đối chiếu chọn từ dev bằng `eval/calibrate_thresholds.py`, "
                "không chọn lại sau khi xem tập test. Tập test chỉ có 30 mẫu giả lập "
                "nên khoảng không chắc chắn rộng."
                if split == "test"
                else "- Ngưỡng đối chiếu chọn từ dev bằng `eval/calibrate_thresholds.py`. "
                "Chưa chạy trên tập test. Kết quả trên dev là số trong mẫu đã dùng để "
                "chọn ngưỡng, nên lạc quan hơn thực tế."
            ),
            "- Campaign đã duyệt và vector là dữ liệu giả lập (`is_sample=true`). Chưa đo trên dữ "
            "liệu thật.",
            "- Chi phí không đo: provider không trả số token trong phản hồi mà pipeline sử dụng.",
            "- Entity suspect được so sánh sau chuẩn hóa (T-06). Giá trị `other` không được tính.",
            "- Số liệu là tổng hợp. Không có nội dung mẫu, ảnh hay đầu ra trong file này.",
            "",
        ]
    )


async def main_async(args: argparse.Namespace) -> int:
    refusal = check_final_run_allowed(args)
    if refusal:
        print(f"Không chạy: {refusal}")
        return 2
    env_file = Path(args.env_file) if args.env_file else BACKEND_DIR / ".env"
    settings = AIProviderSettings(
        _env_file=env_file,
        AI_PROVIDER="openrouter",
        AI_FALLBACK_PROVIDER="openrouter",
    )
    log: list[str] = []
    try:
        rig = build_rig(settings, log)
    except ProviderConfigError as exc:
        print(f"Không chạy được: {exc}. Kiểm tra file .env.")
        return 1

    rows = load_rows(args.split, args.limit)
    try:
        outcomes = await run_rows(rig.pipeline, rows, log)
    finally:
        await rig.close()

    summary = summarize(outcomes)
    now = datetime.now(GMT7)
    report = render(
        date_text=now.strftime("%Y-%m-%d %H:%M"),
        split=args.split,
        summary=summary,
        rig=rig,
    )
    if args.split == "test":
        output = FINAL_TEST_PATH
    else:
        output = (
            Path(args.output)
            if args.output
            else RESULTS_DIR / f"eval_{now.strftime('%Y%m%d')}_{args.split}_b09.md"
        )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(report, encoding="utf-8")
    print(report)
    print(f"Đã ghi {output}")
    return 0


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Eval pipeline thật B-09 (chạy tay).")
    parser.add_argument("--split", choices=["dev", "test"], default="dev")
    parser.add_argument("--limit", type=int, default=0, help="Số mẫu đầu tiên (0 là tất cả).")
    parser.add_argument("--env-file", default="", help="File .env. Mặc định backend/.env.")
    parser.add_argument("--output", default="", help="Đường dẫn file kết quả .md.")
    args = parser.parse_args(argv)
    return asyncio.run(main_async(args))


if __name__ == "__main__":
    raise SystemExit(main())
