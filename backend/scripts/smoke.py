"""Smoke test cho bản deploy (T-14, cổng G3).

Chạy từ máy bất kỳ, chỉ cần `httpx` (đã có trong requirements). Không đọc `.env`, không cần khóa:

    python backend/scripts/smoke.py --base-url https://<backend>.onrender.com \
        --frontend-url https://<app>.vercel.app

Các bước (mỗi bước in PASS, FAIL, WARN hoặc SKIP; thoát mã 1 nếu có FAIL):
1. `/health`: DB ok và `ai_mode` đúng kỳ vọng (mặc định `real`).
2. Blocklist: đủ ba trạng thái `reported`, `pending_verification`, `no_report_found`.
3. Ổ dịch: danh sách có campaign đã duyệt; bản đồ đủ 34 tỉnh/thành, ô ẩn không có số.
4. Kiến thức: có bài viết.
5. Bảo mật: không có endpoint liệt kê report; CORS chỉ cho origin của frontend.
6. Phân tích: gửi một văn bản mẫu, poll đến `completed`, kết quả thật (không `is_stub`).
7. Đóng góp: từ chối đóng góp trả `declined` (không ghi dữ liệu).
8. Trợ lý (cờ `--with-assistant`): trả lời không rỗng.

Bước 6 và 8 gọi mô hình thật nên tốn hạn mức ngày; dùng `--skip-analyze` nếu chỉ cần kiểm tra nhanh.
Render Free ngủ sau 15 phút, nên bước đầu tiên chờ tối đa `--warmup` giây cho `/health`.
"""

from __future__ import annotations

import argparse
import sys
import time
import uuid
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any, Final

import httpx

# Dữ liệu mẫu đã seed trên DB (data/sample/campaigns/blocklist_entities.sample.json).
REPORTED_DOMAIN: Final = "congtac-nhanh.example"
PENDING_PHONE: Final = "0900000123"
UNKNOWN_PHONE: Final = "0900000999"
# Mẫu `known-001` của tập dev, khớp campaign `cv-don-hang-nhanh`.
SAMPLE_TEXT: Final = (
    "Công ty đang tuyển cộng tác viên đẩy đơn. Muốn nhận việc hôm nay, nạp 500.000 đ vào "
    "tài khoản 999912345678 để kích hoạt. Chỉ còn hôm nay."
)
CHAT_QUESTION: Final = "Tôi có cần chuyển tiền để nhận việc này không?"
EVIL_ORIGIN: Final = "https://evil.example"
REGION_COUNT: Final = 34
MIN_REPORTERS: Final = 5
POLL_FIRST_SECONDS: Final = 1.5
POLL_MAX_INTERVAL_SECONDS: Final = 4.0


@dataclass
class Result:
    name: str
    status: str  # PASS, FAIL, WARN, SKIP
    detail: str = ""


@dataclass
class Config:
    expect_ai: str = "real"
    frontend_url: str | None = None
    skip_analyze: bool = False
    with_assistant: bool = False
    warmup_seconds: float = 120.0
    poll_timeout_seconds: float = 120.0
    sleep: Callable[[float], None] = field(default=time.sleep, repr=False)


def _ok(name: str, detail: str = "") -> Result:
    return Result(name, "PASS", detail)


def _fail(name: str, detail: str) -> Result:
    return Result(name, "FAIL", detail)


def _warn(name: str, detail: str) -> Result:
    return Result(name, "WARN", detail)


def _skip(name: str, detail: str) -> Result:
    return Result(name, "SKIP", detail)


def _json(response: httpx.Response) -> Any:
    try:
        return response.json()
    except ValueError:
        return None


def wait_until_healthy(client: httpx.Client, cfg: Config) -> Result:
    """Chờ backend dậy (Render Free ngủ sau 15 phút không có truy cập)."""
    name = "Khởi động backend"
    deadline = time.monotonic() + cfg.warmup_seconds
    last = "chưa có phản hồi"
    while True:
        try:
            response = client.get("/health", timeout=30)
            last = f"HTTP {response.status_code}"
            if response.status_code in (200, 503):
                return _ok(name, last)
        except httpx.HTTPError as exc:
            last = type(exc).__name__
        if time.monotonic() >= deadline:
            return _fail(name, f"không phản hồi sau {cfg.warmup_seconds:.0f}s ({last})")
        cfg.sleep(5)


def check_health(client: httpx.Client, cfg: Config) -> Result:
    name = "/health"
    response = client.get("/health")
    body = _json(response)
    if response.status_code != 200 or not isinstance(body, dict):
        return _fail(name, f"HTTP {response.status_code}: {body}")
    problems = []
    if body.get("status") != "ok":
        problems.append(f"status={body.get('status')}")
    if body.get("db") != "ok":
        problems.append(f"db={body.get('db')}")
    if body.get("ai_mode") != cfg.expect_ai:
        problems.append(f"ai_mode={body.get('ai_mode')} (kỳ vọng {cfg.expect_ai})")
    if problems:
        return _fail(name, "; ".join(problems))
    return _ok(name, f"db=ok ai_mode={body['ai_mode']}")


def _lookup(client: httpx.Client, kind: str, value: str) -> tuple[int, dict[str, Any]]:
    response = client.get("/api/blocklist/lookup", params={"type": kind, "value": value})
    body = _json(response)
    return response.status_code, body if isinstance(body, dict) else {}


def check_blocklist(client: httpx.Client) -> list[Result]:
    results = []
    cases = (
        ("url", REPORTED_DOMAIN, "reported"),
        ("phone", PENDING_PHONE, "pending_verification"),
        ("phone", UNKNOWN_PHONE, "no_report_found"),
    )
    for kind, value, expected in cases:
        name = f"Blocklist {expected}"
        code, body = _lookup(client, kind, value)
        if code != 200:
            results.append(_fail(name, f"HTTP {code}"))
        elif body.get("status") != expected:
            results.append(_fail(name, f"status={body.get('status')}"))
        elif expected == "no_report_found" and not body.get("disclaimer"):
            results.append(_fail(name, "thiếu disclaimer (không được ngụ ý là an toàn)"))
        else:
            results.append(_ok(name))
    return results


def check_outbreaks(client: httpx.Client) -> tuple[Result, str | None]:
    name = "Ổ dịch: danh sách"
    response = client.get("/api/outbreaks", params={"period": "all", "page_size": 100})
    body = _json(response)
    if response.status_code != 200 or not isinstance(body, dict):
        return _fail(name, f"HTTP {response.status_code}"), None
    items = body.get("items") or []
    if not items:
        return _fail(name, "không có campaign nào (chưa seed?)"), None
    if any(item.get("status") != "approved" for item in items):
        return _fail(name, "có campaign chưa được duyệt trong danh sách công khai"), None
    return _ok(name, f"{len(items)} campaign"), str(items[0]["id"])


def check_map(client: httpx.Client, campaign_id: str) -> list[Result]:
    name = "Ổ dịch: bản đồ"
    response = client.get(
        "/api/outbreaks/map", params={"campaign_id": campaign_id, "period": "all"}
    )
    body = _json(response)
    if response.status_code != 200 or not isinstance(body, dict):
        return [_fail(name, f"HTTP {response.status_code}")]
    regions = body.get("regions") or []
    problems = []
    if len(regions) != REGION_COUNT:
        problems.append(f"{len(regions)} tỉnh/thành (kỳ vọng {REGION_COUNT})")
    leaked = [r["code"] for r in regions if r.get("count_hidden") and r.get("reporter_count")]
    if leaked:
        problems.append(f"ô ẩn vẫn có số: {leaked}")
    low = [
        r["code"]
        for r in regions
        if not r.get("count_hidden") and (r.get("reporter_count") or 0) < MIN_REPORTERS
    ]
    if low:
        problems.append(f"ô hiện dưới ngưỡng {MIN_REPORTERS}: {low}")
    results = [_fail(name, "; ".join(problems))] if problems else []
    if not problems:
        visible = sum(1 for r in regions if not r.get("count_hidden"))
        results.append(
            _ok(name, f"{visible}/{len(regions)} tỉnh hiện, is_sample={body.get('is_sample')}")
        )
    missing = client.get(
        "/api/outbreaks/map", params={"campaign_id": "khong-ton-tai", "period": "all"}
    )
    if missing.status_code == 404:
        results.append(_ok("Ổ dịch: campaign lạ trả 404"))
    else:
        results.append(_fail("Ổ dịch: campaign lạ trả 404", f"HTTP {missing.status_code}"))
    return results


def check_knowledge(client: httpx.Client) -> Result:
    name = "Kiến thức"
    response = client.get("/api/knowledge/topics")
    body = _json(response)
    if response.status_code != 200 or not isinstance(body, list) or not body:
        return _fail(name, f"HTTP {response.status_code}, body={type(body).__name__}")
    slug = body[0].get("slug")
    detail = client.get(f"/api/knowledge/topics/{slug}")
    if detail.status_code != 200:
        return _fail(name, f"bài {slug}: HTTP {detail.status_code}")
    return _ok(name, f"{len(body)} bài")


def check_security(client: httpx.Client, cfg: Config) -> list[Result]:
    results = []
    listing = client.get("/api/reports")
    if listing.status_code in (404, 405):
        results.append(_ok("Không có endpoint liệt kê report"))
    else:
        results.append(_fail("Không có endpoint liệt kê report", f"HTTP {listing.status_code}"))
    random_report = client.get(f"/api/reports/{uuid.uuid4()}")
    if random_report.status_code == 404:
        results.append(_ok("report_id ngẫu nhiên trả 404"))
    else:
        results.append(_fail("report_id ngẫu nhiên trả 404", f"HTTP {random_report.status_code}"))
    evil = client.get("/health", headers={"Origin": EVIL_ORIGIN})
    allow = evil.headers.get("access-control-allow-origin")
    if allow in (None, ""):
        results.append(_ok("CORS từ chối origin lạ"))
    else:
        results.append(_fail("CORS từ chối origin lạ", f"Access-Control-Allow-Origin={allow}"))
    if cfg.frontend_url:
        origin = cfg.frontend_url.rstrip("/")
        good = client.get("/health", headers={"Origin": origin})
        allow = good.headers.get("access-control-allow-origin")
        if allow == origin:
            results.append(_ok("CORS cho phép origin của frontend"))
        else:
            results.append(_fail("CORS cho phép origin của frontend", f"nhận {allow!r}"))
    else:
        results.append(_skip("CORS cho phép origin của frontend", "chưa truyền --frontend-url"))
    return results


def check_analysis(client: httpx.Client, cfg: Config) -> tuple[list[Result], str | None]:
    name = "Phân tích văn bản"
    response = client.post("/api/reports/analyze", files={"text": (None, SAMPLE_TEXT)})
    body = _json(response)
    if response.status_code != 202 or not isinstance(body, dict) or "report_id" not in body:
        return [_fail(name, f"gửi lỗi: HTTP {response.status_code} {body}")], None
    report_id = str(body["report_id"])
    deadline = time.monotonic() + cfg.poll_timeout_seconds
    interval = POLL_FIRST_SECONDS
    started = time.monotonic()
    while True:
        cfg.sleep(interval)
        interval = min(interval * 1.5, POLL_MAX_INTERVAL_SECONDS)
        polled = client.get(f"/api/reports/{report_id}")
        data = _json(polled)
        if polled.status_code != 200 or not isinstance(data, dict):
            return [_fail(name, f"poll lỗi: HTTP {polled.status_code}")], report_id
        status = data.get("status")
        if status == "completed":
            break
        if status == "failed":
            return [_fail(name, f"báo cáo failed: {data.get('error')}")], report_id
        if time.monotonic() >= deadline:
            return [_fail(name, f"quá {cfg.poll_timeout_seconds:.0f}s vẫn {status}")], report_id
    elapsed = time.monotonic() - started
    result = data.get("result") or {}
    info = result.get("model_info") or {}
    results = []
    if cfg.expect_ai == "real" and info.get("is_stub") is not False:
        results.append(_fail(name, f"kết quả là stub: model_info={info}"))
    else:
        results.append(
            _ok(
                name,
                f"{result.get('analysis_status')}, rủi ro {result.get('risk_level')}, "
                f"model {info.get('model_id')}, {elapsed:.0f}s",
            )
        )
    if result.get("analysis_status") != "known_campaign":
        results.append(
            _warn(
                "Phân tích khớp campaign mẫu",
                f"analysis_status={result.get('analysis_status')} (kỳ vọng known_campaign)",
            )
        )
    else:
        results.append(
            _ok("Phân tích khớp campaign mẫu", str(result.get("matched_campaigns"))[:80])
        )
    return results, report_id


def check_decline(client: httpx.Client, report_id: str) -> Result:
    name = "Đóng góp: từ chối"
    response = client.post(
        f"/api/reports/{report_id}/contribute",
        json={
            "consent": False,
            "region_code": None,
            "audience_group": None,
            "stats_consent": False,
        },
    )
    body = _json(response)
    if response.status_code != 200 or not isinstance(body, dict):
        return _fail(name, f"HTTP {response.status_code} {body}")
    if body.get("status") != "declined":
        return _fail(name, f"status={body.get('status')}")
    return _ok(name, "declined")


def check_assistant(client: httpx.Client, report_id: str) -> Result:
    name = "Trợ lý"
    response = client.post(
        "/api/assistant/chat",
        json={
            "session_id": f"smoke-{uuid.uuid4().hex[:12]}",
            "report_id": report_id,
            "campaign_id": None,
            "message": CHAT_QUESTION,
        },
        timeout=90,
    )
    body = _json(response)
    if response.status_code != 200 or not isinstance(body, dict):
        return _fail(name, f"HTTP {response.status_code} {body}")
    if not str(body.get("reply") or "").strip():
        return _fail(name, "reply rỗng")
    return _ok(
        name, f"is_grounded={body.get('is_grounded')}, {len(body.get('citations') or [])} trích dẫn"
    )


def run(client: httpx.Client, cfg: Config) -> list[Result]:
    results = [wait_until_healthy(client, cfg)]
    if results[0].status == "FAIL":
        return results
    results.append(check_health(client, cfg))
    results.extend(check_blocklist(client))
    outbreaks, campaign_id = check_outbreaks(client)
    results.append(outbreaks)
    if campaign_id:
        results.extend(check_map(client, campaign_id))
    results.append(check_knowledge(client))
    results.extend(check_security(client, cfg))
    if cfg.skip_analyze:
        results.append(_skip("Phân tích văn bản", "--skip-analyze"))
        return results
    analysis, report_id = check_analysis(client, cfg)
    results.extend(analysis)
    if report_id and analysis[0].status == "PASS":
        results.append(check_decline(client, report_id))
        if cfg.with_assistant:
            results.append(check_assistant(client, report_id))
        else:
            results.append(_skip("Trợ lý", "thêm --with-assistant để kiểm tra"))
    return results


def format_results(results: Sequence[Result]) -> str:
    lines = []
    for result in results:
        suffix = f" - {result.detail}" if result.detail else ""
        lines.append(f"[{result.status:<4}] {result.name}{suffix}")
    counts = {s: sum(1 for r in results if r.status == s) for s in ("PASS", "FAIL", "WARN", "SKIP")}
    lines.append(
        f"Tổng: {counts['PASS']} PASS, {counts['FAIL']} FAIL, {counts['WARN']} WARN, "
        f"{counts['SKIP']} SKIP"
    )
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Smoke test cho bản deploy AegiScam.")
    parser.add_argument(
        "--base-url", required=True, help="URL backend, ví dụ https://x.onrender.com"
    )
    parser.add_argument("--frontend-url", help="URL frontend (kiểm tra CORS).")
    parser.add_argument("--expect-ai", choices=("real", "stub"), default="real")
    parser.add_argument("--skip-analyze", action="store_true", help="Không gọi mô hình thật.")
    parser.add_argument("--with-assistant", action="store_true", help="Kiểm tra cả trợ lý.")
    parser.add_argument("--warmup", type=float, default=120.0, help="Giây chờ backend dậy.")
    parser.add_argument("--poll-timeout", type=float, default=120.0, help="Giây chờ phân tích.")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    cfg = Config(
        expect_ai=args.expect_ai,
        frontend_url=args.frontend_url,
        skip_analyze=args.skip_analyze,
        with_assistant=args.with_assistant,
        warmup_seconds=args.warmup,
        poll_timeout_seconds=args.poll_timeout,
    )
    base_url = args.base_url.rstrip("/")
    with httpx.Client(base_url=base_url, timeout=30, follow_redirects=False) as client:
        results = run(client, cfg)
    print(format_results(results))
    return 1 if any(r.status == "FAIL" for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
