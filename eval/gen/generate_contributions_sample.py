"""Sinh đóng góp giả lập cho bản đồ Ổ dịch (T-13D, D12): contributions.sample.json.

Đầu ra là mảng các hàng sẽ nạp vào bảng `contributions` với `is_sample = true`. Dữ liệu mẫu đi
qua CÙNG đường tổng hợp với dữ liệu thật: API chỉ đếm hàng thỏa
`status='received' AND stats_consent AND campaign_id IS NOT NULL AND region_code IS NOT NULL
AND reporter_hash IS NOT NULL AND is_sample = <nguồn>`, ẩn ô dưới 5 người báo cáo khác nhau.

Bộ sinh xác định: cùng đầu vào, cùng `--seed` và cùng mốc neo thì cùng từng byte đầu ra.

Mốc neo (`--anchor`):
- `campaign` (mặc định): mốc kết thúc của mỗi campaign là `last_seen` (nếu file có), hoặc ngày
  muộn nhất trong `timeline` lúc 00:00 giờ Việt Nam. Các kỳ 7d/30d/90d của API tính theo now()
  nên có thể rỗng khi mốc đã cũ.
- `now`: thời điểm chạy theo UTC, làm tròn xuống đầu ngày để đầu ra ổn định trong cùng ngày. Dùng
  trước Techday để các kỳ có số liệu. Cùng seed thì tập dữ liệu giống hệt, chỉ lệch tịnh tiến thời
  gian.

Phân bố được thiết kế để thử mọi tình huống của bản đồ (xem PLANS). Mỗi "ô" là một cặp
(campaign, tỉnh/thành). Tuổi của đóng góp (số ngày trước mốc neo) rơi vào bốn khoảng, có chừa lề
để các kỳ 7d/30d/90d vẫn đúng khi API chạy muộn hơn mốc neo tới khoảng hai ngày:
d7 (0,5 đến 5), d30 (9 đến 27), d90 (35 đến 85), old (100 đến 170, chỉ lọt kỳ `all`).

Toàn bộ là dữ liệu giả lập (D9): `reporter_hash` là SHA-256 của chuỗi giả `sample-reporter-<n>`,
không có `report_id`, không có số điện thoại hay tài khoản, mọi hàng có `is_sample = true`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
from datetime import UTC, date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Final

K_MIN_REPORTERS: Final = 5
DEFAULT_SEED: Final = 13
ANCHOR_MODES: Final = ("campaign", "now")
VN_TZ: Final = timezone(timedelta(hours=7))

REPO_ROOT: Final = Path(__file__).resolve().parents[2]
DEFAULT_CAMPAIGNS: Final = REPO_ROOT / "data" / "sample" / "campaigns" / "campaigns.sample.json"
DEFAULT_REGIONS: Final = REPO_ROOT / "data" / "sample" / "geo" / "regions.json"
DEFAULT_OUT: Final = REPO_ROOT / "data" / "sample" / "outbreaks" / "contributions.sample.json"

# Khoảng tuổi (ngày trước mốc neo) của từng nhóm thời gian.
BUCKET_DAYS: Final[dict[str, tuple[float, float]]] = {
    "d7": (0.5, 5.0),
    "d30": (9.0, 27.0),
    "d90": (35.0, 85.0),
    "old": (100.0, 170.0),
}

# Mỗi mục là (loại ô, kích thước). Kích thước chỉ dùng cho "recent".
#   recent    >= 5 người trong 7 ngày, phần còn lại rải ở 30d/90d: hiện ở mọi kỳ.
#   edge5     đúng 5 người trong 7 ngày: sát ngưỡng, vẫn hiện.
#   no7d      >= 5 người trong 30 ngày, tối đa 3 người trong 7 ngày: ẩn ở 7d, hiện từ 30d.
#   d90only   >= 5 người trong 90 ngày, tối đa 2 người trong 30 ngày: ẩn ở 7d và 30d.
#   all_only  >= 5 người nhưng đều cũ hơn 90 ngày: chỉ hiện ở kỳ `all`.
#   split     2 đến 4 người trong 7 ngày và thêm ở 30d: ẩn ở 7d, hiện từ 30d.
#   late_split 2 đến 4 người trong 90 ngày và thêm người cũ: ẩn ở 90d, hiện ở `all`.
#   hidden    1 đến 4 người báo cáo khác nhau, mỗi người nhiều lượt: luôn ẩn.
PLANS: Final[dict[str, list[tuple[str, int]]]] = {
    # Nhiều tỉnh hiện: kiểm xếp hạng và thang màu.
    "xac-minh-tai-khoan-online": [
        ("recent", 6),
        ("recent", 9),
        ("recent", 14),
        ("recent", 22),
        ("recent", 38),
        ("edge5", 0),
        ("no7d", 0),
        ("no7d", 0),
        ("no7d", 0),
        ("d90only", 0),
        ("d90only", 0),
        ("all_only", 0),
        ("all_only", 0),
        ("split", 0),
        ("split", 0),
        ("late_split", 0),
        ("hidden", 0),
        ("hidden", 0),
        ("hidden", 0),
        ("hidden", 0),
        ("hidden", 0),
    ],
    "bank-xac-minh-tai-khoan": [
        ("recent", 7),
        ("recent", 12),
        ("recent", 26),
        ("no7d", 0),
        ("no7d", 0),
        ("d90only", 0),
        ("all_only", 0),
        ("split", 0),
        ("hidden", 0),
        ("hidden", 0),
        ("hidden", 0),
        ("hidden", 0),
    ],
    "dau-tu-sinh-loi-24h": [
        ("recent", 8),
        ("recent", 15),
        ("recent", 31),
        ("no7d", 0),
        ("no7d", 0),
        ("d90only", 0),
        ("split", 0),
        ("hidden", 0),
        ("hidden", 0),
        ("hidden", 0),
    ],
    "cv-don-hang-nhanh": [
        ("recent", 6),
        ("recent", 18),
        ("no7d", 0),
        ("d90only", 0),
        ("all_only", 0),
        ("hidden", 0),
        ("hidden", 0),
        ("hidden", 0),
    ],
    "vay-nhanh-khong-the-chap": [
        ("recent", 9),
        ("recent", 20),
        ("no7d", 0),
        ("hidden", 0),
        ("hidden", 0),
    ],
    "nhan-qua-trung-thuong": [
        ("recent", 7),
        ("no7d", 0),
        ("hidden", 0),
        ("hidden", 0),
    ],
    "bank-canh-bao-giao-dich": [
        ("recent", 11),
        ("hidden", 0),
        ("hidden", 0),
        ("hidden", 0),
        ("hidden", 0),
    ],
    # Gần như toàn ô ẩn: kiểm trạng thái "chưa đủ dữ liệu". Chỉ một ô hiện, và chỉ ở kỳ `all`.
    "ho-tro-hoan-tien-gia": [
        ("all_only", 0),
        ("hidden", 0),
        ("hidden", 0),
        ("hidden", 0),
        ("hidden", 0),
        ("hidden", 0),
        ("hidden", 0),
    ],
}
# Campaign chưa có trong PLANS dùng kế hoạch nhỏ này.
DEFAULT_PLAN: Final[list[tuple[str, int]]] = [("recent", 6), ("hidden", 0), ("hidden", 0)]

SAMPLE_SUFFIX: Final = " (Dữ liệu mẫu)"
SUMMARIES: Final[dict[str, tuple[str, ...]]] = {
    "fake_recruitment": (
        "Nhận lời mời làm cộng tác viên đẩy đơn, bị yêu cầu ứng tiền trước để nhận hoa hồng.",
        "Được rủ vào nhóm chat làm nhiệm vụ tăng đơn rồi bị đề nghị chuyển tiền xác nhận.",
        "Tin tuyển việc nhẹ lương cao yêu cầu nạp tiền để mở khóa nhiệm vụ tiếp theo.",
    ),
    "bank_or_authority_impersonation": (
        "Nhận cuộc gọi tự xưng nhân viên ngân hàng, yêu cầu cập nhật sinh trắc học gấp.",
        "Người lạ xưng là cơ quan chức năng, báo tài khoản liên quan vụ việc và đòi xác minh.",
        "Nhận thông báo giao dịch lạ kèm số hỗ trợ, bị hướng dẫn cung cấp mã xác thực.",
    ),
    "investment_scam": (
        "Được mời vào nhóm chuyên gia đọc lệnh hứa lợi nhuận cao trong thời gian ngắn.",
        "Nạp tiền vào sàn đầu tư lạ, khi rút vốn bị yêu cầu đóng thêm phí giải ngân.",
        "Quảng cáo đầu tư sinh lời mỗi ngày dẫn tới nhóm kín có người dẫn dắt.",
    ),
    "loan_scam": (
        "Quảng cáo vay nhanh không thế chấp, bị thu phí hồ sơ trước khi giải ngân.",
        "Được báo hồ sơ vay lỗi và yêu cầu chuyển khoản để mở lại khoản vay.",
        "Nhận tin mời dịch vụ hỗ trợ thu hồi phí vay đã đóng trước đó.",
    ),
    "advance_fee": (
        "Nhận tin báo trúng thưởng và bị yêu cầu đóng phí nhận quà.",
        "Được thông báo nhận quà tri ân nhưng phải chuyển một khoản phí vận chuyển trước.",
        "Cuộc gọi báo trúng thưởng lớn kèm đường dẫn nhận giải đáng ngờ.",
    ),
    "phishing_link": (
        "Nhận tin nhắn mạo danh thông báo điểm thưởng sắp hết hạn kèm liên kết lạ.",
        "Liên kết trong tin nhắn dẫn tới trang giống ngân hàng, đòi nhập thông tin đăng nhập.",
        "Tin nhắn thông báo khóa tài khoản kèm đường dẫn yêu cầu xác minh ngay.",
    ),
    "other_scam": (
        "Người gọi xưng là shipper báo chuyển nhầm tiền và hướng dẫn thao tác lạ.",
        "Bị yêu cầu chia sẻ màn hình để hủy gói dịch vụ không đăng ký.",
        "Được hướng dẫn hoàn tiền qua ứng dụng lạ rồi bị đề nghị chuyển khoản.",
    ),
}
GENERIC_SUMMARIES: Final = (
    "Nhận tin nhắn đáng ngờ yêu cầu chuyển tiền hoặc cung cấp thông tin cá nhân.",
)


def load_campaigns(path: Path) -> list[dict[str, Any]]:
    """Đọc danh sách campaign. Mỗi mục cần `id`, `scenario_family`. Id phải duy nhất."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list) or not data:
        raise ValueError(f"{path.name}: cần một mảng campaign không rỗng")
    seen: set[str] = set()
    for item in data:
        if (
            not isinstance(item, dict)
            or not isinstance(item.get("id"), str)
            or not isinstance(item.get("scenario_family"), str)
        ):
            raise ValueError(f"{path.name}: mục campaign không hợp lệ")
        if item["id"] in seen:
            raise ValueError(f"{path.name}: trùng id campaign {item['id']!r}")
        seen.add(item["id"])
    return data


def load_region_codes(path: Path) -> list[str]:
    """Đọc mã tỉnh/thành từ regions.json (`{"regions": [...]}` hoặc mảng thuần), đã sắp xếp."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict):
        data = data.get("regions")
    if not isinstance(data, list) or not data:
        raise ValueError(f"{path.name}: cần một mảng khu vực không rỗng")
    codes: list[str] = []
    for item in data:
        if not isinstance(item, dict) or not isinstance(item.get("code"), str):
            raise ValueError(f"{path.name}: mục khu vực không hợp lệ")
        if item["code"] in codes:
            raise ValueError(f"{path.name}: trùng mã khu vực {item['code']!r}")
        codes.append(item["code"])
    return sorted(codes)


def _parse_time(value: str) -> datetime:
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=VN_TZ)
    return parsed.astimezone(UTC)


def campaign_anchor(campaign: dict[str, Any]) -> datetime:
    """Mốc kết thúc của campaign (UTC): `last_seen`, nếu thiếu thì ngày muộn nhất của timeline."""
    last_seen = campaign.get("last_seen")
    if isinstance(last_seen, str):
        return _parse_time(last_seen)
    days: list[date] = []
    for event in campaign.get("timeline") or []:
        if isinstance(event, dict) and isinstance(event.get("date"), str):
            days.append(date.fromisoformat(event["date"]))
    if not days:
        raise ValueError(f"campaign {campaign['id']!r} không có last_seen hoặc timeline có ngày")
    latest = max(days)
    return datetime(latest.year, latest.month, latest.day, tzinfo=VN_TZ).astimezone(UTC)


def now_anchor(now: datetime | None = None) -> datetime:
    """Thời điểm chạy (UTC) làm tròn xuống đầu ngày."""
    current = (now or datetime.now(UTC)).astimezone(UTC)
    return current.replace(hour=0, minute=0, second=0, microsecond=0)


def reporter_hash(index: int) -> str:
    """SHA-256 hex (64 ký tự thường) của chuỗi giả `sample-reporter-<index>`."""
    return hashlib.sha256(f"sample-reporter-{index}".encode()).hexdigest()


def _cell_buckets(kind: str, size: int, rng: random.Random) -> dict[str, int]:
    """Số người báo cáo khác nhau của một ô theo từng nhóm thời gian (d7, d30, d90, old)."""
    if kind == "recent":
        if size < K_MIN_REPORTERS:
            raise ValueError("kích thước ô recent phải từ 5 trở lên")
        d7 = max(K_MIN_REPORTERS, size // 2)
        rest = size - d7
        return {"d7": d7, "d30": rest // 2, "d90": rest - rest // 2}
    if kind == "edge5":
        return {"d7": K_MIN_REPORTERS}
    if kind == "no7d":
        return {"d7": rng.randint(0, 3), "d30": rng.randint(5, 12), "d90": rng.randint(0, 6)}
    if kind == "d90only":
        return {"d30": rng.randint(0, 2), "d90": rng.randint(5, 10), "old": rng.randint(0, 4)}
    if kind == "all_only":
        return {"old": rng.randint(5, 9)}
    if kind == "split":
        return {"d7": rng.randint(2, 4), "d30": rng.randint(3, 6)}
    if kind == "late_split":
        return {"d90": rng.randint(2, 4), "old": rng.randint(3, 6)}
    if kind == "hidden":
        buckets: dict[str, int] = {}
        for _ in range(rng.randint(1, K_MIN_REPORTERS - 1)):
            name = rng.choice(tuple(BUCKET_DAYS))
            buckets[name] = buckets.get(name, 0) + 1
        return buckets
    raise ValueError(f"loại ô không hợp lệ: {kind!r}")


def _reports_per_reporter(kind: str, rng: random.Random) -> int:
    """Ô hiện: 1 đến 3 lượt mỗi người. Ô ẩn: 2 đến 5 lượt mỗi người (nhiều lượt hơn số người)."""
    if kind == "hidden":
        return rng.randint(2, 5)
    return rng.choices((1, 2, 3), weights=(6, 3, 1))[0]


def generate_rows(
    campaigns: list[dict[str, Any]],
    region_codes: list[str],
    *,
    seed: int = DEFAULT_SEED,
    anchor: str = "campaign",
    now: datetime | None = None,
) -> list[dict[str, Any]]:
    """Sinh các hàng đóng góp giả lập, đã sắp xếp ổn định."""
    if anchor not in ANCHOR_MODES:
        raise ValueError(f"anchor không hợp lệ: {anchor!r}")
    rng = random.Random(seed)
    fixed_now = now_anchor(now) if anchor == "now" else None
    rows: list[dict[str, Any]] = []
    reporter_index = 0

    for campaign in campaigns:
        campaign_id: str = campaign["id"]
        plan = PLANS.get(campaign_id, DEFAULT_PLAN)
        if len(plan) > len(region_codes):
            raise ValueError(f"kế hoạch của {campaign_id!r} cần nhiều tỉnh/thành hơn danh sách")
        end = fixed_now if fixed_now is not None else campaign_anchor(campaign)
        family: str = campaign["scenario_family"]
        summaries = SUMMARIES.get(family, GENERIC_SUMMARIES)
        groups = [g for g in campaign.get("audience_groups") or [] if isinstance(g, str)] or [
            "other"
        ]
        regions = rng.sample(region_codes, k=len(plan))

        for (kind, size), region in zip(plan, regions, strict=True):
            for bucket, people in _cell_buckets(kind, size, rng).items():
                low, high = BUCKET_DAYS[bucket]
                for _ in range(people):
                    reporter_index += 1
                    digest = reporter_hash(reporter_index)
                    for _ in range(_reports_per_reporter(kind, rng)):
                        age = timedelta(seconds=int(rng.uniform(low, high) * 86400))
                        rows.append(
                            {
                                "campaign_id": campaign_id,
                                "region_code": region,
                                "reporter_hash": digest,
                                "created_at": (end - age).strftime("%Y-%m-%dT%H:%M:%SZ"),
                                "audience_group": rng.choice(groups),
                                "scenario_family": family,
                                "masked_summary": rng.choice(summaries) + SAMPLE_SUFFIX,
                                "status": "received",
                                "stats_consent": True,
                                "is_sample": True,
                            }
                        )

    rows.sort(
        key=lambda r: (r["campaign_id"], r["region_code"], r["created_at"], r["reporter_hash"])
    )
    return rows


def render(rows: list[dict[str, Any]]) -> str:
    """Mỗi hàng một dòng JSON để file gọn và diff dễ đọc."""
    body = ",\n".join("  " + json.dumps(row, ensure_ascii=False) for row in rows)
    return f"[\n{body}\n]\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Sinh contributions.sample.json (dữ liệu giả lập)."
    )
    parser.add_argument("--campaigns", type=Path, default=DEFAULT_CAMPAIGNS)
    parser.add_argument("--regions", type=Path, default=DEFAULT_REGIONS)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--anchor", choices=ANCHOR_MODES, default="campaign")
    args = parser.parse_args(argv)

    rows = generate_rows(
        load_campaigns(args.campaigns),
        load_region_codes(args.regions),
        seed=args.seed,
        anchor=args.anchor,
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes(render(rows).encode("utf-8"))
    print(f"Đã ghi {len(rows)} dòng đóng góp mẫu vào {args.out} (anchor={args.anchor}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
