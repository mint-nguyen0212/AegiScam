"""Kiểm thử bộ dữ liệu mẫu B-05 (DATA_MAU §12).

Test dựng một bộ dữ liệu hợp lệ trong bộ nhớ rồi làm hỏng từng quy tắc để kiểm tra validator
báo đúng lỗi. Không sửa file dữ liệu thật trong repo.
"""

from __future__ import annotations

import copy
import importlib.util
import sys
from pathlib import Path
from typing import Any

import pytest
from PIL import Image, ImageChops

REPO_ROOT = Path(__file__).resolve().parents[3]
GEN_DIR = REPO_ROOT / "data" / "sample" / "eval" / "gen"


def _load(name: str) -> Any:
    spec = importlib.util.spec_from_file_location(name, GEN_DIR / f"{name}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


validator = _load("validate_dataset")
renderer = _load("render_chat_image")

FAMILIES = [
    ("fake_recruitment", "Tuyển cộng tác viên giả", "cv-don-hang-nhanh"),
    ("bank_or_authority_impersonation", "Giả danh ngân hàng", "bank-xac-minh-tai-khoan"),
    ("investment_scam", "Lừa đảo đầu tư", "dau-tu-sinh-loi-24h"),
    ("loan_scam", "Lừa đảo vay tiền", "vay-nhanh-khong-the-chap"),
    ("advance_fee", "Lừa đảo yêu cầu trả phí trước", "nhan-qua-trung-thuong"),
    ("phishing_link", "Lừa đảo qua liên kết giả mạo", "xac-minh-tai-khoan-online"),
    ("other_scam", "Các hình thức lừa đảo khác", "ho-tro-hoan-tien-gia"),
    ("none_detected", "Chưa phát hiện kịch bản lừa đảo", None),
]
GROUP_PREFIX = {
    "known_campaign": "known",
    "campaign_variant": "variant",
    "novel_candidate": "novel",
    "insufficient_evidence": "insuff",
    "legitimate_content": "legit",
    "blocklist_reported": "blrep",
    "blocklist_pending": "blpend",
    "blocklist_missing": "blmiss",
    "multi_evidence": "multi",
    "consent_declined": "consent",
}


def _taxonomy() -> dict[str, Any]:
    return {
        "scenario_families": [
            {
                "id": fam,
                "label_vi": label,
                "description": f"Mô tả {label}.",
                "typical_indicators": ["dấu hiệu mẫu"] if fam != "none_detected" else [],
                "typical_tactics": ["thủ thuật mẫu"] if fam != "none_detected" else [],
            }
            for fam, label, _ in FAMILIES
        ]
    }


def _campaigns() -> list[dict[str, Any]]:
    out = []
    for cid, fam in validator.EXPECTED_CAMPAIGNS.items():
        out.append(
            {
                "id": cid,
                "title": f"Campaign mẫu {cid} (dữ liệu mẫu)",
                "scenario_family": fam,
                "summary": f"Tóm tắt {cid}.",
                "requested_actions": ["Hành động mẫu"],
                "psychological_tactics": ["Thủ thuật mẫu"],
                "indicators": ["Dấu hiệu mẫu"],
                "audience_groups": ["jobseeker"],
                "timeline": [
                    {"date": "2026-09-03", "event": "Báo cáo đầu tiên"},
                    {"date": "2026-09-20", "event": "Mở rộng"},
                    {"date": "2026-10-15", "event": "Báo cáo mới nhất"},
                ],
                "status": "approved",
                "is_sample": True,
            }
        )
    return out


def _blocklist() -> list[dict[str, Any]]:
    entities: list[dict[str, Any]] = []
    for i in range(12):
        entities.append(
            {"type": "domain", "value": f"quick-job{i:02d}.example", "status": "reported"}
        )
    for i in range(8):
        entities.append({"type": "phone", "value": f"0900000{101 + i}", "status": "reported"})
    for i in range(8):
        entities.append({"type": "bank_account", "value": f"9999{i + 1:08d}", "status": "reported"})
    for idx, e in enumerate(entities):
        e.update(
            {
                "campaign_id": "cv-don-hang-nhanh" if idx % 3 == 0 else None,
                "report_count": 3,
                "first_reported_at": "2026-09-03T08:00:00Z",
                "last_reported_at": "2026-10-15T14:30:00Z",
                "is_sample": True,
            }
        )
    # 8 mục pending để đạt khoảng 70% reported.
    for e in entities[-8:]:
        e["status"] = "pending_verification"
    return entities


def _base_sample(group: str, k: int, split: str) -> dict[str, Any]:
    sid = f"{GROUP_PREFIX[group]}-{k + 1:03d}"
    rec: dict[str, Any] = {
        "sample_id": sid,
        "group": group,
        "split": split,
        "text": f"Nội dung mẫu {sid} (dữ liệu tổng hợp).",
        "image_files": [],
        "expected_status": "insufficient_evidence",
        "expected_scenario_family": "none_detected",
        "expected_risk_level": "low",
        "expected_campaign_id": None,
        "expected_target_audience": None,
        "expected_entities": [],
        "expected_blocklist": [],
        "consent": None,
        "is_synthetic": True,
        "reviewed": True,
    }
    if group in ("known_campaign", "consent_declined"):
        rec.update(
            expected_status="known_campaign",
            expected_scenario_family="fake_recruitment",
            expected_risk_level="high",
            expected_campaign_id="cv-don-hang-nhanh",
            expected_target_audience="jobseeker",
        )
    if group == "campaign_variant":
        rec.update(
            expected_status="known_campaign_variant",
            expected_scenario_family="bank_or_authority_impersonation",
            expected_risk_level="high",
            expected_campaign_id="bank-canh-bao-giao-dich",
        )
    if group == "novel_candidate":
        rec.update(expected_status="novel_candidate", expected_scenario_family="investment_scam")
    if group == "legitimate_content":
        rec.update(text=f"Nhắc lịch họp {sid}, phòng 302.")
    if group == "blocklist_reported":
        rec.update(
            expected_status="novel_candidate",
            expected_scenario_family="other_scam",
            expected_risk_level="medium",
            expected_blocklist=[
                {
                    "type": "url",
                    "value": f"quick-job{k:02d}.example",
                    "blocklist_status": "reported",
                }
            ],
        )
    if group == "blocklist_pending":
        rec.update(
            expected_status="novel_candidate",
            expected_scenario_family="other_scam",
            expected_risk_level="medium",
            expected_blocklist=[
                {
                    "type": "bank_account",
                    "value": f"9999{(k % 8) + 1:08d}",
                    "blocklist_status": "pending_verification",
                }
            ],
        )
    if group == "blocklist_missing":
        rec.update(
            expected_status="novel_candidate",
            expected_scenario_family="other_scam",
            expected_risk_level="medium",
            expected_blocklist=[
                {
                    "type": "phone",
                    "value": f"0900000{900 + k:03d}",
                    "blocklist_status": "no_report_found",
                }
            ],
        )
    if group == "multi_evidence":
        rec.update(
            expected_status="novel_candidate",
            expected_scenario_family="fake_recruitment",
            expected_risk_level="high",
            image_files=[f"{sid}_1.png", f"{sid}_2.png"],
        )
    if group == "consent_declined":
        rec["consent"] = False
    if group == "insufficient_evidence":
        rec.update(text=f"Tin nhắn ngắn {sid}.")
    return rec


def _dataset(images_dir: Path) -> dict[str, Any]:
    records: dict[str, list[tuple[str, dict[str, Any]]]] = {"dev": [], "test": []}
    for group in validator.GROUPS:
        for k in range(10):
            split = "dev" if k < 7 else "test"
            rec = _base_sample(group, k, split)
            records[split].append((f"{split}/{group}.jsonl", rec))
            for name in rec["image_files"]:
                Image.new("RGB", (480, 320), "white").save(images_dir / name)
    return {
        "taxonomy": _taxonomy(),
        "campaigns": _campaigns(),
        "blocklist": _blocklist(),
        "records": records,
    }


def _run(data: dict[str, Any], images_dir: Path | None) -> list[Any]:
    tax = validator.validate_taxonomy(data["taxonomy"])
    camp = validator.validate_campaigns(data["campaigns"])
    bl_issues, fixture = validator.validate_blocklist(
        data["blocklist"], set(validator.approved_campaigns(data["campaigns"]))
    )
    ev = validator.validate_eval(data["records"], data["campaigns"], fixture, images_dir)
    return [i for i in tax + camp + bl_issues + ev if i.level == "error"]


@pytest.fixture
def images_dir(tmp_path: Path) -> Path:
    path = tmp_path / "images"
    path.mkdir()
    return path


@pytest.fixture
def data(images_dir: Path) -> dict[str, Any]:
    return _dataset(images_dir)


def _messages(issues: list[Any]) -> str:
    return " | ".join(str(i) for i in issues)


# --- Dữ liệu hợp lệ -----------------------------------------------------------


def test_valid_dataset_passes(data: dict[str, Any], images_dir: Path) -> None:
    assert _run(data, images_dir) == []


# --- Taxonomy -----------------------------------------------------------------


def test_taxonomy_requires_all_eight_families(data: dict[str, Any], images_dir: Path) -> None:
    data["taxonomy"]["scenario_families"].pop()
    issues = _run(data, images_dir)
    assert any("thiếu" in i.message for i in issues), _messages(issues)


def test_taxonomy_uses_label_vi_not_name(data: dict[str, Any], images_dir: Path) -> None:
    item = data["taxonomy"]["scenario_families"][0]
    item["name"] = item.pop("label_vi")
    issues = _run(data, images_dir)
    assert any(i.field == "label_vi" for i in issues), _messages(issues)


def test_taxonomy_must_be_object_with_scenario_families(
    data: dict[str, Any], images_dir: Path
) -> None:
    data["taxonomy"] = data["taxonomy"]["scenario_families"]
    issues = _run(data, images_dir)
    assert any(i.field == "scenario_families" for i in issues), _messages(issues)


# --- Campaign -----------------------------------------------------------------


def test_campaigns_root_must_be_array(data: dict[str, Any], images_dir: Path) -> None:
    data["campaigns"] = {"version": "1", "campaigns": data["campaigns"]}
    issues = _run(data, images_dir)
    assert any("mảng JSON" in i.message for i in issues), _messages(issues)


def test_campaigns_forbid_aggregation_fields(data: dict[str, Any], images_dir: Path) -> None:
    data["campaigns"][0]["first_seen"] = "2026-09-03"
    issues = _run(data, images_dir)
    assert any(i.field == "first_seen" for i in issues), _messages(issues)


def test_campaign_timeline_needs_three_events(data: dict[str, Any], images_dir: Path) -> None:
    data["campaigns"][0]["timeline"].pop()
    issues = _run(data, images_dir)
    assert any(i.field == "timeline" for i in issues), _messages(issues)


def test_campaign_family_must_match_agreed_design(data: dict[str, Any], images_dir: Path) -> None:
    data["campaigns"][0]["scenario_family"] = "loan_scam"
    issues = _run(data, images_dir)
    assert any(i.field == "scenario_family" for i in issues), _messages(issues)


def test_campaign_audience_must_be_enum(data: dict[str, Any], images_dir: Path) -> None:
    data["campaigns"][0]["audience_groups"] = ["teenager"]
    issues = _run(data, images_dir)
    assert any(i.field == "audience_groups" for i in issues), _messages(issues)


# --- Blocklist ----------------------------------------------------------------


def test_blocklist_needs_minimum_counts(data: dict[str, Any], images_dir: Path) -> None:
    data["blocklist"] = [e for e in data["blocklist"] if e["type"] != "phone"]
    issues = _run(data, images_dir)
    assert any(i.field == "phone" for i in issues), _messages(issues)


def test_blocklist_rejects_non_synthetic_phone(data: dict[str, Any], images_dir: Path) -> None:
    phone = next(e for e in data["blocklist"] if e["type"] == "phone")
    phone["value"] = "0912345678"
    issues = _run(data, images_dir)
    assert any("quy ước giả" in i.message for i in issues), _messages(issues)


def test_blocklist_rejects_non_example_domain(data: dict[str, Any], images_dir: Path) -> None:
    domain = next(e for e in data["blocklist"] if e["type"] == "domain")
    domain["value"] = "quick-job.com"
    issues = _run(data, images_dir)
    assert any("quy ước giả" in i.message for i in issues), _messages(issues)


def test_blocklist_first_after_last_is_error(data: dict[str, Any], images_dir: Path) -> None:
    data["blocklist"][0]["first_reported_at"] = "2026-12-01T00:00:00Z"
    issues = _run(data, images_dir)
    assert any("lớn hơn" in i.message for i in issues), _messages(issues)


# --- Evaluation ---------------------------------------------------------------


def test_eval_total_must_be_100(data: dict[str, Any], images_dir: Path) -> None:
    data["records"]["dev"].pop()
    issues = _run(data, images_dir)
    assert any("cần 100" in i.message for i in issues), _messages(issues)


def test_eval_split_must_be_seven_three(data: dict[str, Any], images_dir: Path) -> None:
    name, rec = data["records"]["dev"].pop()
    rec["split"] = "test"
    data["records"]["test"].append((name, rec))
    issues = _run(data, images_dir)
    assert any(i.field == "split" for i in issues), _messages(issues)


def test_blocklist_missing_must_be_absent_from_fixture(
    data: dict[str, Any], images_dir: Path
) -> None:
    missing = next(r for _, r in data["records"]["dev"] if r["group"] == "blocklist_missing")
    data["blocklist"].append(
        {
            "type": "phone",
            "value": missing["expected_blocklist"][0]["value"],
            "status": "reported",
            "campaign_id": None,
            "report_count": 1,
            "first_reported_at": "2026-09-03T08:00:00Z",
            "last_reported_at": "2026-09-03T08:00:00Z",
            "is_sample": True,
        }
    )
    issues = _run(data, images_dir)
    assert any("có trong fixture" in i.message for i in issues), _messages(issues)


def test_blocklist_status_must_match_fixture(data: dict[str, Any], images_dir: Path) -> None:
    rec = next(r for _, r in data["records"]["dev"] if r["group"] == "blocklist_reported")
    rec["expected_blocklist"][0]["blocklist_status"] = "pending_verification"
    issues = _run(data, images_dir)
    assert any(i.field == "expected_blocklist" for i in issues), _messages(issues)


def test_absent_entity_outside_missing_group_must_be_no_report_found(
    data: dict[str, Any], images_dir: Path
) -> None:
    rec = next(r for _, r in data["records"]["dev"] if r["group"] == "novel_candidate")
    rec["expected_blocklist"] = [
        {"type": "phone", "value": "0900000950", "blocklist_status": "reported"}
    ]
    issues = _run(data, images_dir)
    assert any(i.field == "expected_blocklist" for i in issues), _messages(issues)


def test_absent_entity_with_no_report_found_is_accepted(
    data: dict[str, Any], images_dir: Path
) -> None:
    rec = next(r for _, r in data["records"]["dev"] if r["group"] == "novel_candidate")
    rec["expected_blocklist"] = [
        {"type": "phone", "value": "0900000950", "blocklist_status": "no_report_found"}
    ]
    assert _run(data, images_dir) == []


def test_domain_lookup_must_use_url_type(data: dict[str, Any], images_dir: Path) -> None:
    rec = next(r for _, r in data["records"]["dev"] if r["group"] == "blocklist_reported")
    rec["expected_blocklist"][0]["type"] = "domain"
    issues = _run(data, images_dir)
    assert any(i.field == "expected_blocklist" for i in issues), _messages(issues)


def test_multi_evidence_needs_two_or_three_images(data: dict[str, Any], images_dir: Path) -> None:
    rec = next(r for _, r in data["records"]["dev"] if r["group"] == "multi_evidence")
    rec["image_files"] = rec["image_files"][:1]
    issues = _run(data, images_dir)
    assert any("2 đến 3" in i.message for i in issues), _messages(issues)


def test_missing_image_file_is_reported(data: dict[str, Any], images_dir: Path) -> None:
    rec = next(r for _, r in data["records"]["dev"] if r["group"] == "multi_evidence")
    (images_dir / rec["image_files"][0]).unlink()
    issues = _run(data, images_dir)
    assert any("không tìm thấy ảnh" in i.message for i in issues), _messages(issues)


def test_image_name_must_follow_sample_id(data: dict[str, Any], images_dir: Path) -> None:
    rec = next(r for _, r in data["records"]["dev"] if r["group"] == "multi_evidence")
    rec["image_files"] = ["multi_001_1.png", rec["image_files"][1]]
    issues = _run(data, images_dir)
    assert any("quy ước" in i.message for i in issues), _messages(issues)


def test_consent_declined_requires_false(data: dict[str, Any], images_dir: Path) -> None:
    rec = next(r for _, r in data["records"]["dev"] if r["group"] == "consent_declined")
    rec["consent"] = True
    issues = _run(data, images_dir)
    assert any(i.field == "consent" for i in issues), _messages(issues)


def test_known_campaign_must_reference_approved_campaign(
    data: dict[str, Any], images_dir: Path
) -> None:
    rec = next(r for _, r in data["records"]["dev"] if r["group"] == "known_campaign")
    rec["expected_campaign_id"] = "chien-dich-khong-co"
    issues = _run(data, images_dir)
    assert any(i.field == "expected_campaign_id" for i in issues), _messages(issues)


def test_novel_candidate_must_have_no_campaign(data: dict[str, Any], images_dir: Path) -> None:
    rec = next(r for _, r in data["records"]["dev"] if r["group"] == "novel_candidate")
    rec["expected_campaign_id"] = "cv-don-hang-nhanh"
    issues = _run(data, images_dir)
    assert any(i.field == "expected_campaign_id" for i in issues), _messages(issues)


def test_legitimate_content_requires_low_none(data: dict[str, Any], images_dir: Path) -> None:
    rec = next(r for _, r in data["records"]["dev"] if r["group"] == "legitimate_content")
    rec["expected_risk_level"] = "high"
    issues = _run(data, images_dir)
    assert any(i.field == "expected_risk_level" for i in issues), _messages(issues)


def test_duplicate_text_between_dev_and_test(data: dict[str, Any], images_dir: Path) -> None:
    dev_rec = data["records"]["dev"][0][1]
    test_rec = copy.deepcopy(data["records"]["test"][0][1])
    test_rec["text"] = dev_rec["text"]
    data["records"]["test"][0] = (data["records"]["test"][0][0], test_rec)
    issues = _run(data, images_dir)
    assert any(i.field == "text" for i in issues), _messages(issues)


def test_require_reviewed_flags_unreviewed(data: dict[str, Any], images_dir: Path) -> None:
    data["records"]["dev"][0][1]["reviewed"] = False
    tax = validator.validate_taxonomy(data["taxonomy"])
    camp = validator.validate_campaigns(data["campaigns"])
    _, fixture = validator.validate_blocklist(
        data["blocklist"], set(validator.approved_campaigns(data["campaigns"]))
    )
    ev = validator.validate_eval(
        data["records"], data["campaigns"], fixture, images_dir, require_reviewed=True
    )
    assert any(i.field == "reviewed" for i in ev), _messages(tax + camp + ev)


# --- Ảnh hội thoại ------------------------------------------------------------


def test_render_writes_png_with_fixed_width(tmp_path: Path) -> None:
    out = renderer.render_chat_image(
        [renderer.ChatMessage(sender="Bạn", text="Chào bạn, xác nhận giúp mình.", outgoing=False)],
        tmp_path / "x.png",
    )
    with Image.open(out) as img:
        assert img.size[0] == renderer.WIDTH
        assert img.size[1] >= renderer.MIN_HEIGHT


def test_watermark_is_drawn_in_corner(tmp_path: Path) -> None:
    with_wm = renderer.render_chat_image([], tmp_path / "a.png", watermark=True)
    without = renderer.render_chat_image([], tmp_path / "b.png", watermark=False)
    with Image.open(with_wm) as a, Image.open(without) as b:
        diff = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).getbbox()
    assert diff is not None
    assert diff[0] > renderer.WIDTH // 2 and diff[1] > renderer.MIN_HEIGHT // 2


def test_vietnamese_diacritics_change_glyphs(tmp_path: Path) -> None:
    plain = renderer.render_chat_image(
        [renderer.ChatMessage(sender="", text="e", outgoing=True)],
        tmp_path / "e.png",
        watermark=False,
    )
    accent = renderer.render_chat_image(
        [renderer.ChatMessage(sender="", text="ệ", outgoing=True)],
        tmp_path / "ê.png",
        watermark=False,
    )
    with Image.open(plain) as a, Image.open(accent) as b:
        assert ImageChops.difference(a.convert("RGB"), b.convert("RGB")).getbbox() is not None


def test_crop_transform_reduces_size(tmp_path: Path) -> None:
    out = renderer.render_chat_image(
        [renderer.ChatMessage(sender="", text="Mẫu cắt lệch", outgoing=True)],
        tmp_path / "crop.png",
        transform="crop",
    )
    with Image.open(out) as img:
        assert img.size[0] < renderer.WIDTH


def test_each_title_has_its_own_header_color(tmp_path: Path) -> None:
    colors = set()
    for title in ("Zalo", "SMS", "Messenger", "Telegram"):
        out = renderer.render_chat_image(
            [], tmp_path / f"{title}.png", title=title, watermark=False
        )
        with Image.open(out) as img:
            colors.add(img.convert("RGB").getpixel((5, 5)))
    assert len(colors) == 4


def test_browser_title_uses_page_layout() -> None:
    assert renderer.style_for("Trình duyệt").layout == "page"
    assert renderer.style_for("Zalo").layout == "bubble"


def test_unknown_title_falls_back_to_default_style() -> None:
    assert renderer.style_for("Ứng dụng lạ") == renderer.DEFAULT_STYLE


def test_invalid_transform_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        renderer.render_chat_image([], tmp_path / "x.png", transform="xoay")
