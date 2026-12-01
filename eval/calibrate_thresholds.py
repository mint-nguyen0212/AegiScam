"""Calibrate ngưỡng đối chiếu campaign trên tập DEV (B-09, bước 5). Chỉ đọc dev.

Hai pha:
1. `--collect`: chạy pipeline thật trên dev (cần OPENROUTER_API_KEY và VOYAGE_API_KEY trong .env)
   và ghi số liệu quyết định của từng mẫu vào file tạm (ngoài repo). File chỉ có số, mã
   campaign và trạng thái, không có nội dung mẫu.
2. Mặc định: đọc file tạm, grid search ngưỡng `known`, `strong`, `variant`, rồi in bảng.
   Chọn cấu hình có độ chính xác cao nhất. Hòa thì ưu tiên ít nhận nhầm `known` hơn, rồi ngưỡng
   cao hơn (bảo thủ).

Tập test không được đọc. Trọng số điểm (W_*) và MIN_INDICATORS cố định trong config, không dò.
Sau khi chọn, sửa `DEFAULT_THRESHOLDS` trong `backend/app/ai/decision/config.py` bằng tay và
ghi bảng vào docs/AI_DESIGN.md.

Ví dụ (cwd là thư mục gốc repo):
    python eval/calibrate_thresholds.py --collect --env-file "<đường dẫn backend/.env>"
    python eval/calibrate_thresholds.py
"""

# ruff: noqa: E402
from __future__ import annotations

import argparse
import asyncio
import itertools
import json
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = REPO_ROOT / "backend"
sys.path.insert(0, str(BACKEND_DIR))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import run_eval as ev

from app.ai.decision.config import (
    DEFAULT_THRESHOLDS,
    W_ENTITY,
    W_SCENARIO,
    W_SIMILARITY,
    Thresholds,
)
from app.ai.decision.rules import Candidate, DecisionInput, Indicators, decide
from app.ai.providers.config import AIProviderSettings
from app.schemas.ai_enums import ScenarioFamily

CACHE_PATH = Path(tempfile.gettempdir()) / "aegis-b09" / "calibration_dev.jsonl"
KNOWN = frozenset({"known_campaign", "known_campaign_variant"})
MAX_FALSE_KNOWN = 0
SCORE_STATUSES = (
    "known_campaign",
    "known_campaign_variant",
    "novel_candidate",
    "insufficient_evidence",
)


def serialize(row: dict[str, Any], result: Any, trace: Any) -> dict[str, Any]:
    """Chỉ giữ số liệu cần cho grid search. Không lưu văn bản, tóm tắt hay lý do."""
    di = trace.decision_input
    ind = di.indicators
    return {
        "sample_id": row["sample_id"],
        "group": row["group"],
        "expected_status": row["expected_status"],
        "expected_campaign": row.get("expected_campaign_id") or None,
        "skipped": di.skipped,
        "extraction_ok": di.extraction_ok,
        "scenario": di.scenario.value if di.scenario is not None else None,
        "confidence": di.confidence,
        "indicators": [
            ind.requested_action,
            ind.psychological_tactic,
            ind.suspect_entity,
            ind.suspicious_span,
        ]
        if ind is not None
        else None,
        "reported_entity": di.reported_entity,
        "matching_available": di.matching_available,
        "candidates": [
            {
                "campaign_id": c.campaign_id,
                "score": c.score,
                "similarity": c.similarity,
                "entity_overlap": c.entity_overlap,
                "scenario_match": c.scenario_match,
                "shared_tactic": c.shared_tactic,
                "has_difference": c.has_difference,
            }
            for c in di.candidates
        ],
        "pipeline_status": result.analysis_status.value,
        "pipeline_campaign": result.matched_campaigns[0].campaign_id
        if result.matched_campaigns
        else None,
        "error": None,
    }


def to_input(rec: dict[str, Any]) -> DecisionInput:
    indicators = Indicators(*rec["indicators"]) if rec["indicators"] is not None else None
    candidates = tuple(
        Candidate(
            campaign_id=c["campaign_id"],
            title="",
            score=c["score"],
            similarity=c["similarity"],
            entity_overlap=c["entity_overlap"],
            scenario_match=c["scenario_match"],
            shared_tactic=c["shared_tactic"],
            has_difference=c["has_difference"],
        )
        for c in rec["candidates"]
    )
    return DecisionInput(
        skipped=rec["skipped"],
        extraction_ok=rec["extraction_ok"],
        scenario=ScenarioFamily(rec["scenario"]) if rec["scenario"] else None,
        confidence=rec["confidence"],
        indicators=indicators,
        reported_entity=rec["reported_entity"],
        matching_available=rec["matching_available"],
        candidates=candidates,
    )


async def collect(settings: AIProviderSettings, cache: Path) -> int:
    rows = ev.load_dev_rows(0)
    log: list[str] = []
    rig = ev.build_rig(settings, log)
    records: list[dict[str, Any]] = []
    try:
        for index, row in enumerate(rows, start=1):
            log.clear()
            try:
                result, trace = await rig.pipeline.run_traced(ev.report_from_row(row))
                records.append(serialize(row, result, trace))
            except Exception as exc:  # Chỉ ghi tên loại lỗi, không ghi nội dung.
                records.append(
                    {
                        "sample_id": row["sample_id"],
                        "group": row["group"],
                        "expected_status": row["expected_status"],
                        "expected_campaign": row.get("expected_campaign_id") or None,
                        "error": type(exc).__name__,
                    }
                )
            print(f"thu thập {index}/{len(rows)}", flush=True)
    finally:
        await rig.close()

    cache.parent.mkdir(parents=True, exist_ok=True)
    with cache.open("w", encoding="utf-8", newline="\n") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(f"Đã ghi số liệu dev vào {cache} ({len(records)} mẫu).")
    return 0


def load_cache(cache: Path) -> list[dict[str, Any]]:
    with cache.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def evaluate(records: list[dict[str, Any]], thresholds: Thresholds) -> dict[str, Any]:
    correct = 0
    false_known = 0
    wrong_campaign = 0
    agree_with_pipeline = 0
    confusion: Counter[tuple[str, str]] = Counter()
    for rec in records:
        if rec.get("error"):
            confusion[(rec["expected_status"], "lỗi")] += 1
            continue
        decision = decide(to_input(rec), thresholds)
        status = decision.status.value
        campaign = decision.matched.campaign_id if decision.matched is not None else None
        expected = rec["expected_status"]
        ok = status == expected and (expected not in KNOWN or campaign == rec["expected_campaign"])
        correct += int(ok)
        if status in KNOWN and expected not in KNOWN:
            false_known += 1
        if status in KNOWN and expected in KNOWN and campaign != rec["expected_campaign"]:
            wrong_campaign += 1
        agree_with_pipeline += int(status == rec["pipeline_status"])
        confusion[(expected, status)] += 1
    return {
        "accuracy": correct / len(records),
        "correct": correct,
        "false_known": false_known,
        "wrong_campaign": wrong_campaign,
        "agree_with_pipeline": agree_with_pipeline,
        "confusion": confusion,
    }


def grid() -> list[Thresholds]:
    known_values = [round(0.50 + 0.05 * i, 2) for i in range(10)]
    strong_values = [round(0.50 + 0.05 * i, 2) for i in range(10)]
    # Ngưỡng variant từ 0.45 trở lên: trùng thực thể và cùng nhóm (0.40) không đủ để thành variant.
    variant_values = [round(0.45 + 0.05 * i, 2) for i in range(10)]
    return [
        Thresholds(known=k, strong=s, variant=v)
        for k, s, v in itertools.product(known_values, strong_values, variant_values)
        if v <= k
    ]


def _triple(values: list[float]) -> str:
    if not values:
        return "không có"
    ordered = sorted(values)
    median = ordered[len(ordered) // 2]
    return f"{ordered[0]:.3f} / {median:.3f} / {ordered[-1]:.3f}"


def score_distribution(records: list[dict[str, Any]]) -> list[str]:
    """Phân bố điểm và sim của campaign đúng, tách theo nhãn kỳ vọng. Chỉ số tổng hợp."""
    header = (
        "| Nhãn kỳ vọng | Mẫu | Sim campaign đúng (min / median / max) "
        "| Điểm (min / median / max) |"
    )
    lines = [header, "|---|---|---|---|"]
    for status in SCORE_STATUSES:
        sims: list[float] = []
        scores: list[float] = []
        count = 0
        for rec in records:
            if rec.get("error") or rec["expected_status"] != status:
                continue
            count += 1
            for cand in rec["candidates"]:
                if cand["campaign_id"] == rec["expected_campaign"]:
                    if cand["similarity"] is not None:
                        sims.append(cand["similarity"])
                    scores.append(cand["score"])
        lines.append(f"| {status} | {count} | {_triple(sims)} | {_triple(scores)} |")
    return lines


def report(records: list[dict[str, Any]]) -> int:
    total = len(records)
    results = [(thr, evaluate(records, thr)) for thr in grid()]
    results.sort(
        key=lambda item: (
            -item[1]["correct"],
            item[1]["false_known"],
            -item[0].known,
            -item[0].strong,
        )
    )
    default = evaluate(records, DEFAULT_THRESHOLDS)
    # Ràng buộc: không nhận nhầm known trên dev. Kết luận sai là chiến dịch đã biết là lỗi nặng
    # nhất, nên không đổi lấy thêm mẫu đúng. Trong nhóm thỏa ràng buộc mới tối đa số đúng.
    eligible = [item for item in results if item[1]["false_known"] <= MAX_FALSE_KNOWN]
    unconstrained_thr, unconstrained = results[0]
    if not eligible:
        print("Không có cấu hình nào thỏa ràng buộc không nhận nhầm known.")
        return 1
    best_thr, best = eligible[0]

    print("Calibrate ngưỡng đối chiếu B-09. Chọn từ dev, chưa chạm test.")
    print(
        f"Số mẫu dev: {total}. Trọng số cố định: sim={W_SIMILARITY}, "
        f"entity={W_ENTITY}, scenario={W_SCENARIO}."
    )
    print(
        f"Ngưỡng hiện tại (DEFAULT_THRESHOLDS): known={DEFAULT_THRESHOLDS.known}, "
        f"strong={DEFAULT_THRESHOLDS.strong}, variant={DEFAULT_THRESHOLDS.variant}."
    )
    print(
        f"  Độ chính xác: {default['correct']}/{total} ({default['accuracy']:.1%}), "
        f"nhận nhầm known: {default['false_known']}, sai campaign: "
        f"{default['wrong_campaign']}, khớp pipeline: {default['agree_with_pipeline']}/{total}."
    )
    print()
    print("Top 10 cấu hình (sắp theo số đúng, ít nhận nhầm known, ngưỡng cao hơn):")
    print("| known | strong | variant | Đúng | Tỉ lệ | Nhận nhầm known | Sai campaign |")
    print("|---|---|---|---|---|---|---|")
    for thr, res in results[:10]:
        print(
            f"| {thr.known:.2f} | {thr.strong:.2f} | {thr.variant:.2f} | "
            f"{res['correct']}/{total} | {res['accuracy']:.1%} | {res['false_known']} | "
            f"{res['wrong_campaign']} |"
        )
    print()
    print(
        f"Tốt nhất không ràng buộc: known={unconstrained_thr.known:.2f}, "
        f"strong={unconstrained_thr.strong:.2f}, variant={unconstrained_thr.variant:.2f}. "
        f"Đúng {unconstrained['correct']}/{total}, nhận nhầm known "
        f"{unconstrained['false_known']}."
    )
    print(
        f"Cấu hình được chọn (nhận nhầm known ≤ {MAX_FALSE_KNOWN}): "
        f"known={best_thr.known:.2f}, strong={best_thr.strong:.2f}, "
        f"variant={best_thr.variant:.2f}. Đúng {best['correct']}/{total} "
        f"({best['accuracy']:.1%}), nhận nhầm known {best['false_known']}."
    )
    print("Ma trận nhãn (kỳ vọng → dự đoán, cấu hình được chọn):")
    for (expected, predicted), count in sorted(best["confusion"].items()):
        print(f"  {expected} → {predicted}: {count}")
    print()
    print("Phân bố điểm và sim của campaign đúng (dev, tổng hợp):")
    for line in score_distribution(records):
        print(line)
    return 0


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Calibrate ngưỡng B-09 trên dev.")
    parser.add_argument("--collect", action="store_true", help="Chạy pipeline thật trên dev.")
    parser.add_argument("--env-file", default="", help="File .env (khi --collect).")
    parser.add_argument("--cache", default=str(CACHE_PATH), help="File số liệu tạm.")
    args = parser.parse_args(argv)
    cache = Path(args.cache)

    if args.collect:
        env_file = Path(args.env_file) if args.env_file else BACKEND_DIR / ".env"
        settings = AIProviderSettings(
            _env_file=env_file,
            AI_PROVIDER="openrouter",
            AI_FALLBACK_PROVIDER="openrouter",
        )
        code = asyncio.run(collect(settings, cache))
        if code != 0:
            return code
    if not cache.is_file():
        print("Chưa có số liệu dev. Chạy lại với --collect và --env-file.")
        return 1
    return report(load_cache(cache))


if __name__ == "__main__":
    raise SystemExit(main())
