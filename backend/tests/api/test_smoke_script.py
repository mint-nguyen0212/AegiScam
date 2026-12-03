"""Smoke test của bản deploy (T-14): logic PASS/FAIL, không gọi mạng thật."""

from collections.abc import Callable
from typing import Any

import httpx
import pytest

from scripts.smoke import Config, Result, format_results, run

FRONTEND = "https://app.example"
REPORT_ID = "11111111-1111-4111-8111-111111111111"


def _regions(*, leak: bool = False, low_visible: bool = False) -> list[dict[str, Any]]:
    regions: list[dict[str, Any]] = []
    for index in range(1, 35):
        code = f"{index:02d}"
        if index <= 3:
            regions.append(
                {"code": code, "name": f"T{code}", "reporter_count": 9, "count_hidden": False}
            )
        else:
            regions.append(
                {"code": code, "name": f"T{code}", "reporter_count": None, "count_hidden": True}
            )
    if leak:
        regions[10]["reporter_count"] = 3
    if low_visible:
        regions[0]["reporter_count"] = 4
    return regions


def _make_handler(
    *,
    ai_mode: str = "real",
    is_stub: bool = False,
    leak: bool = False,
    low_visible: bool = False,
    cors_allow: Callable[[str | None], str | None] | None = None,
    listing_status: int = 404,
    contribute_status: str = "declined",
    analysis_status: str = "known_campaign",
) -> Callable[[httpx.Request], httpx.Response]:
    def allow(origin: str | None) -> str | None:
        return origin if origin == FRONTEND else None

    cors = cors_allow or allow

    def handler(request: httpx.Request) -> httpx.Response:
        path, method = request.url.path, request.method
        origin = request.headers.get("origin")
        headers = {}
        value = cors(origin)
        if value:
            headers["access-control-allow-origin"] = value
        params = dict(request.url.params)

        def reply(status: int, body: Any) -> httpx.Response:
            return httpx.Response(status, json=body, headers=headers)

        if path == "/health":
            return reply(200, {"status": "ok", "ai_mode": ai_mode, "db": "ok"})
        if path == "/api/blocklist/lookup":
            value = params["value"]
            status = {
                "congtac-nhanh.example": "reported",
                "0900000123": "pending_verification",
            }.get(value, "no_report_found")
            return reply(
                200, {"status": status, "disclaimer": "Chưa có báo cáo, chưa chắc an toàn."}
            )
        if path == "/api/outbreaks":
            return reply(200, {"items": [{"id": "cv-don-hang-nhanh", "status": "approved"}]})
        if path == "/api/outbreaks/map":
            if params.get("campaign_id") != "cv-don-hang-nhanh":
                return reply(404, {"error": {"code": "not_found"}})
            return reply(
                200,
                {
                    "regions": _regions(leak=leak, low_visible=low_visible),
                    "is_sample": True,
                },
            )
        if path == "/api/knowledge/topics":
            return reply(200, [{"slug": "phishing"}])
        if path == "/api/knowledge/topics/phishing":
            return reply(200, {"slug": "phishing"})
        if path == "/api/reports" and method == "GET":
            return reply(listing_status, {})
        if path == "/api/reports/analyze" and method == "POST":
            return reply(202, {"report_id": REPORT_ID, "status": "processing"})
        if path == f"/api/reports/{REPORT_ID}":
            return reply(
                200,
                {
                    "status": "completed",
                    "result": {
                        "analysis_status": analysis_status,
                        "risk_level": "high",
                        "matched_campaigns": [{"campaign_id": "cv-don-hang-nhanh"}],
                        "model_info": {"is_stub": is_stub, "model_id": "m"},
                    },
                },
            )
        if path.startswith("/api/reports/") and method == "GET":
            return reply(404, {"error": {"code": "not_found"}})
        if path == f"/api/reports/{REPORT_ID}/contribute":
            return reply(200, {"status": contribute_status, "message": "ok"})
        if path == "/api/assistant/chat":
            return reply(200, {"reply": "Không.", "citations": [], "is_grounded": False})
        return reply(404, {})

    return handler


def _run(handler: Callable[[httpx.Request], httpx.Response], **cfg: Any) -> list[Result]:
    config = Config(frontend_url=FRONTEND, sleep=lambda _s: None, **cfg)
    with httpx.Client(base_url="http://backend.test", transport=httpx.MockTransport(handler)) as c:
        return run(c, config)


def _by_name(results: list[Result], fragment: str) -> Result:
    return next(r for r in results if fragment in r.name)


def test_happy_path_has_no_failures() -> None:
    results = _run(_make_handler(), with_assistant=True)
    assert [r for r in results if r.status == "FAIL"] == []
    assert _by_name(results, "Phân tích văn bản").status == "PASS"
    assert _by_name(results, "Đóng góp: từ chối").status == "PASS"
    assert _by_name(results, "Trợ lý").status == "PASS"


def test_stub_result_fails_when_real_is_expected() -> None:
    results = _run(_make_handler(is_stub=True))
    assert _by_name(results, "Phân tích văn bản").status == "FAIL"


def test_ai_mode_mismatch_fails_health() -> None:
    results = _run(_make_handler(ai_mode="stub"))
    assert _by_name(results, "/health").status == "FAIL"


def test_expect_stub_accepts_stub_backend() -> None:
    results = _run(_make_handler(ai_mode="stub", is_stub=True), expect_ai="stub")
    assert [r for r in results if r.status == "FAIL"] == []


def test_hidden_region_with_number_fails_map() -> None:
    results = _run(_make_handler(leak=True), skip_analyze=True)
    assert _by_name(results, "bản đồ").status == "FAIL"


def test_visible_region_below_threshold_fails_map() -> None:
    results = _run(_make_handler(low_visible=True), skip_analyze=True)
    assert _by_name(results, "bản đồ").status == "FAIL"


def test_wildcard_cors_fails() -> None:
    results = _run(_make_handler(cors_allow=lambda origin: "*"), skip_analyze=True)
    assert _by_name(results, "CORS từ chối origin lạ").status == "FAIL"


def test_missing_cors_for_frontend_fails() -> None:
    results = _run(_make_handler(cors_allow=lambda origin: None), skip_analyze=True)
    assert _by_name(results, "CORS cho phép origin của frontend").status == "FAIL"


def test_report_listing_endpoint_fails() -> None:
    results = _run(_make_handler(listing_status=200), skip_analyze=True)
    assert _by_name(results, "liệt kê report").status == "FAIL"


def test_contribution_decline_must_return_declined() -> None:
    results = _run(_make_handler(contribute_status="received"))
    assert _by_name(results, "Đóng góp: từ chối").status == "FAIL"


def test_unknown_campaign_status_is_only_a_warning() -> None:
    results = _run(_make_handler(analysis_status="insufficient_evidence"))
    assert _by_name(results, "khớp campaign mẫu").status == "WARN"
    assert [r for r in results if r.status == "FAIL"] == []


def test_skip_analyze_makes_no_analysis_request() -> None:
    seen: list[str] = []
    inner = _make_handler()

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.url.path)
        return inner(request)

    results = _run(handler, skip_analyze=True)
    assert "/api/reports/analyze" not in seen
    assert _by_name(results, "Phân tích văn bản").status == "SKIP"


def test_unreachable_backend_fails_warmup_quickly() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("down", request=request)

    results = _run(handler, warmup_seconds=0)
    assert [r.status for r in results] == ["FAIL"]


@pytest.mark.parametrize("status", ["PASS", "FAIL", "WARN", "SKIP"])
def test_format_results_lists_every_status(status: str) -> None:
    text = format_results([Result("A", status, "chi tiết")])
    assert f"[{status:<4}] A - chi tiết" in text
    assert "Tổng:" in text
