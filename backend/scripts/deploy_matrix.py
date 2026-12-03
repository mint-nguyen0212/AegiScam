"""Ma trận kiểm thử §9 (handoff) trên bản deploy (T-14). Chạy tay, gọi mô hình thật.

    python backend/scripts/deploy_matrix.py --base-url https://<backend>.onrender.com \
        --output docs/deploy_matrix_result.md

Dùng các mẫu của tập `dev` (`data/sample/eval/dev/dev.jsonl`) và ảnh ở `data/sample/images/`.
Chỉ cần `httpx`, không đọc `.env`. Kết quả (bảng Markdown) không chứa nội dung mẫu, chỉ có mã
mẫu, nhãn kỳ vọng, nhãn nhận được và tên campaign. Mỗi mẫu phân tích tốn một lượt hạn mức AI.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Final

import httpx

REPO_ROOT: Final = Path(__file__).resolve().parents[2]
DEV_PATH: Final = REPO_ROOT / "data" / "sample" / "eval" / "dev" / "dev.jsonl"
IMAGES_DIR: Final = REPO_ROOT / "data" / "sample" / "images"
GMT7: Final = timezone(timedelta(hours=7))
POLL_TIMEOUT_SECONDS: Final = 120.0


@dataclass(frozen=True)
class Case:
    number: int
    group: str
    sample_id: str
    note: str = ""


ANALYSIS_CASES: Final = (
    Case(1, "Known campaign", "known-001"),
    Case(2, "Campaign variant", "variant-001", "nhánh variant đang tắt theo cấu hình (4B)"),
    Case(3, "Novel candidate", "novel-001"),
    Case(4, "Insufficient evidence", "insuff-001"),
    Case(5, "Legitimate content", "legit-001"),
    Case(9, "Multi-evidence", "multi-001"),
)
BLOCKLIST_CASES: Final = (
    (6, "Blocklist reported", "url", "congtac-nhanh.example", "reported"),
    (7, "Blocklist pending", "phone", "0900000123", "pending_verification"),
    (8, "Blocklist missing", "phone", "0900000999", "no_report_found"),
)


@dataclass
class Row:
    number: int
    group: str
    expected: str
    actual: str
    verdict: str
    detail: str = ""
    notes: list[str] = field(default_factory=list)


def load_samples() -> dict[str, dict[str, Any]]:
    rows = [json.loads(line) for line in DEV_PATH.open(encoding="utf-8") if line.strip()]
    return {row["sample_id"]: row for row in rows}


def submit(client: httpx.Client, sample: dict[str, Any]) -> httpx.Response:
    fields: list[tuple[str, tuple[Any, ...]]] = []
    if sample.get("text"):
        fields.append(("text", (None, sample["text"])))
    handles = []
    for name in sample.get("image_files") or []:
        data = (IMAGES_DIR / name).read_bytes()
        handles.append(("images", (name, data, "image/png")))
    return client.post("/api/reports/analyze", files=fields + handles)


def poll(client: httpx.Client, report_id: str) -> tuple[dict[str, Any] | None, float]:
    started = time.monotonic()
    interval = 1.5
    while time.monotonic() - started < POLL_TIMEOUT_SECONDS:
        time.sleep(interval)
        interval = min(interval * 1.5, 4.0)
        response = client.get(f"/api/reports/{report_id}")
        body = response.json() if response.status_code == 200 else {}
        if body.get("status") in {"completed", "failed"}:
            return body, time.monotonic() - started
    return None, time.monotonic() - started


def storage_is_private(client: httpx.Client, signed_url: str) -> tuple[bool, str]:
    """Signed URL phải tải được; đổi sang đường dẫn công khai (bỏ token) phải bị từ chối."""
    signed = httpx.get(signed_url, timeout=30)
    if signed.status_code != 200:
        return False, f"signed URL trả HTTP {signed.status_code}"
    public = signed_url.split("?")[0].replace("/object/sign/", "/object/public/")
    anonymous = httpx.get(public, timeout=30)
    if anonymous.status_code == 200:
        return False, "URL công khai KHÔNG có token vẫn tải được"
    return True, f"signed 200, công khai {anonymous.status_code}"


def run_analysis(
    client: httpx.Client, case: Case, sample: dict[str, Any]
) -> tuple[Row, str | None]:
    expected = sample["expected_status"]
    response = submit(client, sample)
    if response.status_code != 202:
        return Row(case.number, case.group, expected, f"HTTP {response.status_code}", "FAIL"), None
    report_id = response.json()["report_id"]
    body, elapsed = poll(client, report_id)
    if body is None:
        return Row(case.number, case.group, expected, "quá thời gian", "FAIL"), report_id
    if body["status"] == "failed":
        error = (body.get("error") or {}).get("code")
        return Row(case.number, case.group, expected, f"failed ({error})", "FAIL"), report_id
    result = body["result"]
    actual = result["analysis_status"]
    matched = [m["campaign_id"] for m in result.get("matched_campaigns") or []]
    info = result["model_info"]
    detail = (
        f"rủi ro {result['risk_level']}; {result['scenario_family']}; "
        f"campaign {matched[0] if matched else '-'}"
        f" (kỳ vọng {sample.get('expected_campaign_id') or '-'}); {elapsed:.0f}s"
    )
    notes = []
    verdict = "PASS" if actual == expected else "KHÁC KỲ VỌNG"
    if info.get("is_stub"):
        verdict, notes = "FAIL", notes + ["kết quả là stub"]
    row = Row(case.number, case.group, expected, actual, verdict, detail, notes)
    if case.note and verdict != "PASS":
        row.notes.append(case.note)
    if case.sample_id == "multi-001":
        images = [e for e in body.get("evidences", []) if e["kind"] == "image"]
        texts = [e for e in body.get("evidences", []) if e["kind"] == "text"]
        expected_images = len(sample.get("image_files") or [])
        ok = report_id and len(images) == expected_images and len(texts) == 1
        row.notes.append(
            f"một report có {len(texts)} evidence văn bản và {len(images)} evidence ảnh "
            f"(kỳ vọng 1 và {expected_images}): {'ĐẠT' if ok else 'KHÔNG ĐẠT'}"
        )
        if not ok:
            row.verdict = "FAIL"
        urls = [e["signed_url"] for e in images if e.get("signed_url")]
        if urls:
            private, why = storage_is_private(client, urls[0])
            row.notes.append(
                f"ảnh nằm ở bucket private: {'ĐẠT' if private else 'KHÔNG ĐẠT'} ({why})"
            )
            if not private:
                row.verdict = "FAIL"
    return row, report_id


def run_blocklist(client: httpx.Client, case: tuple[int, str, str, str, str]) -> Row:
    number, group, kind, value, expected = case
    response = client.get("/api/blocklist/lookup", params={"type": kind, "value": value})
    body = response.json() if response.status_code == 200 else {}
    actual = body.get("status", f"HTTP {response.status_code}")
    row = Row(number, group, expected, actual, "PASS" if actual == expected else "FAIL")
    if expected == "no_report_found":
        has_notice = bool(body.get("disclaimer"))
        row.notes.append(
            f"có lưu ý không đồng nghĩa an toàn: {'ĐẠT' if has_notice else 'KHÔNG ĐẠT'}"
        )
        if not has_notice:
            row.verdict = "FAIL"
    return row


def run_decline(client: httpx.Client, report_id: str | None) -> Row:
    expected = "declined (vẫn xem được kết quả)"
    if not report_id:
        return Row(10, "Consent declined", expected, "không có report", "FAIL")
    result = client.get(f"/api/reports/{report_id}")
    viewable = result.status_code == 200 and result.json().get("status") == "completed"
    response = client.post(
        f"/api/reports/{report_id}/contribute",
        json={
            "consent": False,
            "region_code": None,
            "audience_group": None,
            "stats_consent": False,
        },
    )
    status = (
        response.json().get("status")
        if response.status_code == 200
        else f"HTTP {response.status_code}"
    )
    after = client.get(f"/api/reports/{report_id}")
    still = after.status_code == 200 and after.json().get("status") == "completed"
    ok = status == "declined" and viewable and still
    row = Row(
        10,
        "Consent declined",
        expected,
        f"{status}; xem kết quả trước/sau: {viewable}/{still}",
        "PASS" if ok else "FAIL",
    )
    return row


def render(rows: list[Row], base_url: str, now: datetime) -> str:
    lines = [
        f"# Ma trận kiểm thử §9 trên bản deploy ({now.strftime('%Y-%m-%d %H:%M')} giờ Việt Nam)",
        "",
        f"Backend: `{base_url}`. Mẫu: tập `dev` (`data/sample/eval/dev/dev.jsonl`), "
        "dữ liệu giả lập. Script: `backend/scripts/deploy_matrix.py`. "
        "Bảng không chứa nội dung mẫu.",
        "",
        "| # | Nhóm | Kỳ vọng | Nhận được | Kết quả | Chi tiết |",
        "|---|---|---|---|---|---|",
    ]
    for row in sorted(rows, key=lambda r: r.number):
        detail = row.detail + ("; " if row.detail and row.notes else "") + "; ".join(row.notes)
        cells = (row.number, row.group, row.expected, row.actual, row.verdict, detail)
        lines.append("| " + " | ".join(str(cell) for cell in cells) + " |")
    counts = {v: sum(1 for r in rows if r.verdict == v) for v in ("PASS", "KHÁC KỲ VỌNG", "FAIL")}
    lines += [
        "",
        f"Tổng: {counts['PASS']} PASS, {counts['KHÁC KỲ VỌNG']} khác kỳ vọng, "
        f"{counts['FAIL']} FAIL ({len(rows)} nhóm).",
        "`KHÁC KỲ VỌNG` nghĩa là hệ thống chạy được và trả kết quả hợp lệ nhưng nhãn khác nhãn "
        "của tập dev; không phải lỗi hạ tầng. `FAIL` là lỗi chức năng hoặc hạ tầng.",
    ]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Ma trận kiểm thử §9 trên bản deploy.")
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--output", default="")
    parser.add_argument(
        "--pause", type=float, default=7.0, help="Giây nghỉ giữa các mẫu (rate limit)."
    )
    args = parser.parse_args(argv)
    samples = load_samples()
    rows: list[Row] = []
    first_report: str | None = None
    with httpx.Client(base_url=args.base_url.rstrip("/"), timeout=60) as client:
        client.get("/health", timeout=180)
        for index, case in enumerate(ANALYSIS_CASES):
            if index:
                time.sleep(args.pause)
            row, report_id = run_analysis(client, case, samples[case.sample_id])
            rows.append(row)
            if first_report is None and report_id and row.verdict != "FAIL":
                first_report = report_id
        rows.extend(run_blocklist(client, case) for case in BLOCKLIST_CASES)
        rows.append(run_decline(client, first_report))
    report = render(rows, args.base_url, datetime.now(GMT7))
    if args.output:
        Path(args.output).write_text(report, encoding="utf-8")
    print(report)
    return 1 if any(r.verdict == "FAIL" for r in rows) else 0


if __name__ == "__main__":
    raise SystemExit(main())
