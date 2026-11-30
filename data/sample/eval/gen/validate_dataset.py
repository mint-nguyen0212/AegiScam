"""Kiểm tra bộ dữ liệu mẫu B-05 theo DATA_MAU.md §9.3.

Cách dùng (từ thư mục gốc repo):
    python data/sample/eval/gen/validate_dataset.py [--require-reviewed]

Thoát mã 0 khi không có lỗi, 1 khi có lỗi. Cảnh báo không làm thất bại kiểm tra.
Không nới quy tắc để dữ liệu sai qua kiểm tra.
"""

from __future__ import annotations

import argparse
import json
import logging
import re
import sys
from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO_ROOT / "backend"))

from PIL import Image  # noqa: E402

from app.schemas.ai_enums import (  # noqa: E402
    AnalysisStatus,
    AudienceGroup,
    BlocklistStatus,
    CampaignStatus,
    RiskLevel,
    ScenarioFamily,
)

GROUPS = (
    "known_campaign",
    "campaign_variant",
    "novel_candidate",
    "insufficient_evidence",
    "legitimate_content",
    "blocklist_reported",
    "blocklist_pending",
    "blocklist_missing",
    "multi_evidence",
    "consent_declined",
)
EXPECTED_CAMPAIGNS = {
    "cv-don-hang-nhanh": "fake_recruitment",
    "bank-xac-minh-tai-khoan": "bank_or_authority_impersonation",
    "dau-tu-sinh-loi-24h": "investment_scam",
    "vay-nhanh-khong-the-chap": "loan_scam",
    "nhan-qua-trung-thuong": "advance_fee",
    "xac-minh-tai-khoan-online": "phishing_link",
    "ho-tro-hoan-tien-gia": "other_scam",
    "bank-canh-bao-giao-dich": "bank_or_authority_impersonation",
}
FIXTURE_TYPES = ("domain", "phone", "bank_account")
LOOKUP_TYPES = ("url", "phone", "bank_account")
ENTITY_TYPES = ("domain", "phone", "bank_account")
CAMPAIGN_REQUIRED = (
    "id",
    "title",
    "scenario_family",
    "summary",
    "requested_actions",
    "psychological_tactics",
    "indicators",
    "audience_groups",
    "timeline",
    "status",
    "is_sample",
)
CAMPAIGN_FORBIDDEN = ("first_seen", "last_seen", "report_count", "distinct_reporters")
TAXONOMY_REQUIRED = ("id", "label_vi", "description", "typical_indicators", "typical_tactics")
EVAL_REQUIRED = (
    "sample_id",
    "group",
    "split",
    "text",
    "image_files",
    "expected_status",
    "expected_scenario_family",
    "expected_risk_level",
    "expected_campaign_id",
    "expected_target_audience",
    "expected_entities",
    "expected_blocklist",
    "consent",
    "is_synthetic",
    "reviewed",
)
SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
PHONE = re.compile(r"^0900000\d{3}$")
BANK = re.compile(r"^9999\d{8}$")
MIN_IMAGE_W = 400
MIN_IMAGE_H = 240

logger = logging.getLogger("validate_dataset")


@dataclass(frozen=True)
class Issue:
    file: str
    where: str
    field: str
    message: str
    level: str = "error"

    def __str__(self) -> str:
        return f"[{self.level}] {self.file} ({self.where}) {self.field}: {self.message}"


def _err(file: str, where: str, field: str, message: str) -> Issue:
    return Issue(file, where, field, message, "error")


def _is_str(value: Any) -> bool:
    return isinstance(value, str) and value.strip() != ""


def _is_str_list(value: Any) -> bool:
    return isinstance(value, list) and all(_is_str(v) for v in value)


def _parse_utc(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value.endswith("Z"):
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _synthetic_ok(entity_type: str, value: str) -> bool:
    if entity_type == "domain" or entity_type == "url":
        return value.endswith(".example")
    if entity_type == "phone":
        return bool(PHONE.match(value))
    if entity_type == "bank_account":
        return bool(BANK.match(value))
    return False


# --- Taxonomy -----------------------------------------------------------------


def validate_taxonomy(data: Any, file: str = "taxonomy.json") -> list[Issue]:
    issues: list[Issue] = []
    if not isinstance(data, dict) or not isinstance(data.get("scenario_families"), list):
        return [_err(file, "root", "scenario_families", "phải là object có mảng scenario_families")]
    items = data["scenario_families"]
    if len(items) != 8:
        issues.append(_err(file, "root", "scenario_families", f"có {len(items)} mục, cần 8"))
    ids: list[str] = []
    for idx, item in enumerate(items):
        where = f"mục {idx}"
        if not isinstance(item, dict):
            issues.append(_err(file, where, "-", "phải là object"))
            continue
        ids.append(str(item.get("id", "")))
        for field in TAXONOMY_REQUIRED:
            if field not in item:
                issues.append(_err(file, where, field, "thiếu field"))
        if not _is_str(item.get("label_vi")):
            issues.append(_err(file, where, "label_vi", "phải là chuỗi không rỗng"))
        if not _is_str(item.get("description")):
            issues.append(_err(file, where, "description", "phải là chuỗi không rỗng"))
        for field in ("typical_indicators", "typical_tactics"):
            if field in item and not _is_str_list(item[field]):
                issues.append(_err(file, where, field, "phải là mảng chuỗi"))
    dup = [k for k, v in Counter(ids).items() if v > 1]
    if dup:
        issues.append(_err(file, "root", "id", f"trùng id: {dup}"))
    expected = {e.value for e in ScenarioFamily}
    if set(ids) != expected:
        issues.append(
            _err(
                file,
                "root",
                "id",
                f"thiếu {sorted(expected - set(ids))}, thừa {sorted(set(ids) - expected)}",
            )
        )
    return issues


# --- Campaigns ----------------------------------------------------------------


def validate_campaigns(data: Any, file: str = "campaigns.sample.json") -> list[Issue]:
    issues: list[Issue] = []
    if not isinstance(data, list):
        return [_err(file, "root", "-", "phải là mảng JSON (không có envelope)")]
    if len(data) != 8:
        issues.append(_err(file, "root", "-", f"có {len(data)} campaign, cần 8"))
    ids: list[str] = []
    for idx, item in enumerate(data):
        where = str(item.get("id", f"mục {idx}")) if isinstance(item, dict) else f"mục {idx}"
        if not isinstance(item, dict):
            issues.append(_err(file, where, "-", "phải là object"))
            continue
        ids.append(str(item.get("id", "")))
        for field in CAMPAIGN_REQUIRED:
            if field not in item:
                issues.append(_err(file, where, field, "thiếu field"))
        for field in CAMPAIGN_FORBIDDEN:
            if field in item:
                issues.append(_err(file, where, field, "không được có trong file mẫu (B-09)"))
        cid = item.get("id")
        if not (_is_str(cid) and SLUG.match(cid)):
            issues.append(_err(file, where, "id", "phải là slug thường, không dấu"))
        elif cid in EXPECTED_CAMPAIGNS and item.get("scenario_family") != EXPECTED_CAMPAIGNS[cid]:
            issues.append(
                _err(file, where, "scenario_family", f"phải là {EXPECTED_CAMPAIGNS[cid]}")
            )
        if not _is_str(item.get("title")):
            issues.append(_err(file, where, "title", "phải là chuỗi không rỗng"))
        if not _is_str(item.get("summary")):
            issues.append(_err(file, where, "summary", "phải là chuỗi không rỗng"))
        family = item.get("scenario_family")
        if family not in {e.value for e in ScenarioFamily} or family == "none_detected":
            issues.append(
                _err(
                    file,
                    where,
                    "scenario_family",
                    "phải là một family thuộc enum, không phải none_detected",
                )
            )
        for field in ("requested_actions", "psychological_tactics", "indicators"):
            if not (_is_str_list(item.get(field)) and item.get(field)):
                issues.append(_err(file, where, field, "phải là mảng chuỗi không rỗng"))
        groups = item.get("audience_groups")
        if not (isinstance(groups, list) and groups):
            issues.append(_err(file, where, "audience_groups", "phải là mảng không rỗng"))
        else:
            allowed = {e.value for e in AudienceGroup}
            for g in groups:
                if g not in allowed:
                    issues.append(
                        _err(file, where, "audience_groups", f"giá trị không hợp lệ: {g!r}")
                    )
        timeline = item.get("timeline")
        if not (isinstance(timeline, list) and len(timeline) == 3):
            issues.append(_err(file, where, "timeline", "phải có đúng 3 sự kiện"))
        else:
            for ev in timeline:
                ok = isinstance(ev, dict) and _is_str(ev.get("event"))
                date_str = ev.get("date") if isinstance(ev, dict) else None
                if not (isinstance(date_str, str) and DATE.match(date_str)):
                    ok = False
                else:
                    try:
                        date.fromisoformat(date_str)
                    except ValueError:
                        ok = False
                if not ok:
                    issues.append(_err(file, where, "timeline", f"sự kiện sai định dạng: {ev!r}"))
        if item.get("status") != CampaignStatus.APPROVED.value:
            issues.append(_err(file, where, "status", "phải là approved"))
        if item.get("is_sample") is not True:
            issues.append(_err(file, where, "is_sample", "phải là true"))
    if len(set(ids)) != len(ids):
        issues.append(_err(file, "root", "id", "trùng id campaign"))
    if set(ids) != set(EXPECTED_CAMPAIGNS):
        issues.append(
            _err(
                file,
                "root",
                "id",
                "id không khớp bảng 8 campaign. "
                f"Thiếu {sorted(set(EXPECTED_CAMPAIGNS) - set(ids))}, "
                f"thừa {sorted(set(ids) - set(EXPECTED_CAMPAIGNS))}",
            )
        )
    return issues


def approved_campaigns(data: Any) -> dict[str, dict[str, Any]]:
    if not isinstance(data, list):
        return {}
    return {
        c["id"]: c
        for c in data
        if isinstance(c, dict) and c.get("status") == CampaignStatus.APPROVED.value
    }


# --- Blocklist fixture --------------------------------------------------------


def validate_blocklist(
    data: Any, campaign_ids: set[str], file: str = "blocklist_entities.sample.json"
) -> tuple[list[Issue], dict[tuple[str, str], str]]:
    """Trả về danh sách lỗi và chỉ mục (type, value) → status của fixture."""
    issues: list[Issue] = []
    index: dict[tuple[str, str], str] = {}
    if not isinstance(data, list):
        return [_err(file, "root", "-", "phải là mảng JSON")], index
    counts = Counter(e.get("type") for e in data if isinstance(e, dict))
    if len(data) < 28:
        issues.append(_err(file, "root", "-", f"có {len(data)} thực thể, cần ít nhất 28"))
    for t, need in (("domain", 12), ("phone", 8), ("bank_account", 8)):
        if counts.get(t, 0) < need:
            issues.append(_err(file, "root", t, f"có {counts.get(t, 0)}, cần ít nhất {need}"))
    seen: set[tuple[str, str]] = set()
    reported = 0
    for idx, e in enumerate(data):
        where = f"mục {idx}"
        if not isinstance(e, dict):
            issues.append(_err(file, where, "-", "phải là object"))
            continue
        etype, value, status = e.get("type"), e.get("value"), e.get("status")
        if etype not in FIXTURE_TYPES:
            issues.append(_err(file, where, "type", f"không hợp lệ: {etype!r}"))
        if not _is_str(value):
            issues.append(_err(file, where, "value", "phải là chuỗi không rỗng"))
        elif etype in FIXTURE_TYPES and not _synthetic_ok(etype, value):
            issues.append(_err(file, where, "value", f"không đúng quy ước giả: {value!r}"))
        if status not in (
            BlocklistStatus.REPORTED.value,
            BlocklistStatus.PENDING_VERIFICATION.value,
        ):
            issues.append(_err(file, where, "status", f"không hợp lệ: {status!r}"))
        if status == BlocklistStatus.REPORTED.value:
            reported += 1
        cid = e.get("campaign_id")
        if cid is not None and cid not in campaign_ids:
            issues.append(_err(file, where, "campaign_id", f"campaign không tồn tại: {cid!r}"))
        rc = e.get("report_count")
        if not (isinstance(rc, int) and not isinstance(rc, bool) and rc >= 0):
            issues.append(_err(file, where, "report_count", "phải là số nguyên không âm"))
        first, last = _parse_utc(e.get("first_reported_at")), _parse_utc(e.get("last_reported_at"))
        if first is None or last is None:
            issues.append(
                _err(
                    file, where, "first/last_reported_at", "phải là ISO-8601 UTC (kết thúc bằng Z)"
                )
            )
        elif first > last:
            issues.append(_err(file, where, "first_reported_at", "lớn hơn last_reported_at"))
        if e.get("is_sample") is not True:
            issues.append(_err(file, where, "is_sample", "phải là true"))
        key = (str(etype), str(value))
        if key in seen:
            issues.append(_err(file, where, "value", f"trùng thực thể {key}"))
        seen.add(key)
        index[key] = str(status)
    if data and isinstance(data, list):
        share = reported / len(data)
        if not 0.6 <= share <= 0.8:
            issues.append(
                Issue(
                    file,
                    "root",
                    "status",
                    f"tỷ lệ reported {share:.0%}, mục tiêu khoảng 70%",
                    "warning",
                )
            )
    return issues, index


# --- Evaluation ---------------------------------------------------------------


def validate_eval(
    records: dict[str, list[tuple[str, dict[str, Any]]]],
    campaigns: Any,
    fixture: dict[tuple[str, str], str],
    images_dir: Path | None,
    *,
    require_reviewed: bool = False,
) -> list[Issue]:
    """records: {"dev": [(tên file, bản ghi)], "test": [...]}."""
    issues: list[Issue] = []
    approved = approved_campaigns(campaigns)
    all_samples: list[tuple[str, str, dict[str, Any]]] = []
    for split in ("dev", "test"):
        for file, rec in records.get(split, []):
            all_samples.append((split, file, rec))

    if len(all_samples) != 100:
        issues.append(_err("eval", "tổng", "-", f"có {len(all_samples)} mẫu, cần 100"))
    counts = Counter((rec.get("group"), split) for split, _, rec in all_samples)
    for g in GROUPS:
        dev_n, test_n = counts.get((g, "dev"), 0), counts.get((g, "test"), 0)
        if (dev_n, test_n) != (7, 3):
            issues.append(_err("eval", g, "split", f"dev={dev_n}, test={test_n}, cần 7 và 3"))
    unknown = {rec.get("group") for _, _, rec in all_samples} - set(GROUPS)
    if unknown:
        issues.append(
            _err("eval", "tổng", "group", f"nhóm không hợp lệ: {sorted(map(str, unknown))}")
        )

    ids = [rec.get("sample_id") for _, _, rec in all_samples]
    dup_ids = [k for k, v in Counter(ids).items() if v > 1]
    if dup_ids:
        issues.append(_err("eval", "tổng", "sample_id", f"trùng: {dup_ids}"))

    texts: dict[str, set[str]] = {"dev": set(), "test": set()}
    for split, file, rec in all_samples:
        where = str(rec.get("sample_id", file))
        issues.extend(
            _check_record(file, where, split, rec, approved, fixture, images_dir, require_reviewed)
        )
        text = rec.get("text")
        if _is_str(text):
            norm = " ".join(text.lower().split())
            texts[split].add(norm)
    overlap = texts["dev"] & texts["test"]
    if overlap:
        issues.append(
            _err("eval", "dev/test", "text", f"{len(overlap)} nội dung trùng giữa dev và test")
        )
    return issues


def _check_record(
    file: str,
    where: str,
    split: str,
    rec: dict[str, Any],
    approved: dict[str, dict[str, Any]],
    fixture: dict[tuple[str, str], str],
    images_dir: Path | None,
    require_reviewed: bool,
) -> list[Issue]:
    issues: list[Issue] = []
    for field in EVAL_REQUIRED:
        if field not in rec:
            issues.append(_err(file, where, field, "thiếu field"))
    if rec.get("split") != split:
        issues.append(_err(file, where, "split", f"phải là {split}"))
    status = rec.get("expected_status")
    if status not in {e.value for e in AnalysisStatus}:
        issues.append(_err(file, where, "expected_status", f"không hợp lệ: {status!r}"))
    fam = rec.get("expected_scenario_family")
    if fam not in {e.value for e in ScenarioFamily}:
        issues.append(_err(file, where, "expected_scenario_family", f"không hợp lệ: {fam!r}"))
    if rec.get("expected_risk_level") not in {e.value for e in RiskLevel}:
        issues.append(_err(file, where, "expected_risk_level", "không hợp lệ"))
    aud = rec.get("expected_target_audience")
    if aud is not None and aud not in {e.value for e in AudienceGroup}:
        issues.append(_err(file, where, "expected_target_audience", f"không hợp lệ: {aud!r}"))
    if rec.get("is_synthetic") is not True:
        issues.append(_err(file, where, "is_synthetic", "phải là true"))
    if not isinstance(rec.get("reviewed"), bool):
        issues.append(_err(file, where, "reviewed", "phải là boolean"))
    elif require_reviewed and rec["reviewed"] is not True:
        issues.append(_err(file, where, "reviewed", "chưa được duyệt tay"))
    text = rec.get("text")
    if text is not None and not isinstance(text, str):
        issues.append(_err(file, where, "text", "phải là chuỗi hoặc null"))

    group = rec.get("group")
    cid = rec.get("expected_campaign_id")
    if group in ("known_campaign", "campaign_variant"):
        if cid not in approved:
            issues.append(
                _err(
                    file,
                    where,
                    "expected_campaign_id",
                    f"campaign phải tồn tại và approved: {cid!r}",
                )
            )
        elif fam != approved[cid].get("scenario_family"):
            issues.append(
                _err(file, where, "expected_scenario_family", "không khớp family của campaign")
            )
    if group == "known_campaign" and status != AnalysisStatus.KNOWN_CAMPAIGN.value:
        issues.append(_err(file, where, "expected_status", "phải là known_campaign"))
    if group == "campaign_variant" and status != AnalysisStatus.KNOWN_CAMPAIGN_VARIANT.value:
        issues.append(_err(file, where, "expected_status", "phải là known_campaign_variant"))
    if group == "novel_candidate":
        if status != AnalysisStatus.NOVEL_CANDIDATE.value:
            issues.append(_err(file, where, "expected_status", "phải là novel_candidate"))
        if cid is not None:
            issues.append(_err(file, where, "expected_campaign_id", "phải là null"))
    if group == "insufficient_evidence" and status != AnalysisStatus.INSUFFICIENT_EVIDENCE.value:
        issues.append(_err(file, where, "expected_status", "phải là insufficient_evidence"))
    if group == "legitimate_content":
        if status != AnalysisStatus.INSUFFICIENT_EVIDENCE.value:
            issues.append(_err(file, where, "expected_status", "phải là insufficient_evidence"))
        if fam != ScenarioFamily.NONE_DETECTED.value:
            issues.append(_err(file, where, "expected_scenario_family", "phải là none_detected"))
        if rec.get("expected_risk_level") != RiskLevel.LOW.value:
            issues.append(_err(file, where, "expected_risk_level", "phải là low"))
    if group == "consent_declined" and rec.get("consent") is not False:
        issues.append(_err(file, where, "consent", "phải là false"))

    issues.extend(_check_entities(file, where, group, rec, fixture))
    issues.extend(_check_images(file, where, rec, images_dir))
    return issues


def _check_entities(
    file: str,
    where: str,
    group: Any,
    rec: dict[str, Any],
    fixture: dict[tuple[str, str], str],
) -> list[Issue]:
    issues: list[Issue] = []
    for ent in rec.get("expected_entities") or []:
        if not (
            isinstance(ent, dict) and ent.get("type") in ENTITY_TYPES and _is_str(ent.get("value"))
        ):
            issues.append(_err(file, where, "expected_entities", f"sai cấu trúc: {ent!r}"))
            continue
        if ent.get("role") != "suspect":
            issues.append(_err(file, where, "expected_entities", "role phải là suspect"))
        if not _synthetic_ok(ent["type"], ent["value"]):
            issues.append(
                _err(file, where, "expected_entities", f"không đúng quy ước giả: {ent['value']!r}")
            )

    blocklist = rec.get("expected_blocklist") or []
    if group in ("blocklist_reported", "blocklist_pending", "blocklist_missing") and not blocklist:
        issues.append(
            _err(file, where, "expected_blocklist", "nhóm blocklist phải có ít nhất một thực thể")
        )
    for ent in blocklist:
        if not (
            isinstance(ent, dict) and ent.get("type") in LOOKUP_TYPES and _is_str(ent.get("value"))
        ):
            issues.append(
                _err(file, where, "expected_blocklist", f"sai cấu trúc hoặc loại tra cứu: {ent!r}")
            )
            continue
        if ent.get("blocklist_status") not in {e.value for e in BlocklistStatus}:
            issues.append(_err(file, where, "expected_blocklist", "blocklist_status không hợp lệ"))
            continue
        if not _synthetic_ok(ent["type"], ent["value"]):
            issues.append(
                _err(file, where, "expected_blocklist", f"không đúng quy ước giả: {ent['value']!r}")
            )
        key_type = "domain" if ent["type"] == "url" else ent["type"]
        key = (key_type, ent["value"])
        fixture_status = fixture.get(key)
        if group == "blocklist_missing":
            if fixture_status is not None:
                issues.append(_err(file, where, "expected_blocklist", f"{key} có trong fixture"))
            if ent["blocklist_status"] != BlocklistStatus.NO_REPORT_FOUND.value:
                issues.append(_err(file, where, "expected_blocklist", "phải là no_report_found"))
        elif fixture_status is None:
            # Thực thể không có trong fixture: kết quả tra cứu là no_report_found (DATA_MAU §6.5).
            if ent["blocklist_status"] != BlocklistStatus.NO_REPORT_FOUND.value:
                issues.append(
                    _err(
                        file,
                        where,
                        "expected_blocklist",
                        f"{key} không có trong fixture nên phải là no_report_found",
                    )
                )
        elif ent["blocklist_status"] != fixture_status:
            issues.append(
                _err(
                    file,
                    where,
                    "expected_blocklist",
                    f"{key} phải có status {fixture_status} theo fixture",
                )
            )
        if group == "blocklist_reported" and fixture_status not in (
            None,
            BlocklistStatus.REPORTED.value,
        ):
            issues.append(
                _err(file, where, "expected_blocklist", f"{key} không ở trạng thái reported")
            )
        if group == "blocklist_pending" and fixture_status not in (
            None,
            BlocklistStatus.PENDING_VERIFICATION.value,
        ):
            issues.append(
                _err(file, where, "expected_blocklist", f"{key} không ở trạng thái pending")
            )
    return issues


def _check_images(
    file: str, where: str, rec: dict[str, Any], images_dir: Path | None
) -> list[Issue]:
    issues: list[Issue] = []
    files = rec.get("image_files")
    if not _is_str_list(files):
        return [_err(file, where, "image_files", "phải là mảng chuỗi")]
    if rec.get("group") == "multi_evidence" and not (2 <= len(files) <= 3):
        issues.append(
            _err(file, where, "image_files", f"multi_evidence cần 2 đến 3 ảnh, có {len(files)}")
        )
    sample_id = str(rec.get("sample_id", ""))
    pattern = re.compile(rf"^{re.escape(sample_id)}_\d+\.png$")
    for name in files:
        if not pattern.match(name):
            issues.append(_err(file, where, "image_files", f"tên ảnh không đúng quy ước: {name}"))
        if images_dir is None:
            continue
        path = images_dir / name
        if not path.is_file():
            issues.append(_err(file, where, "image_files", f"không tìm thấy ảnh: {name}"))
            continue
        try:
            with Image.open(path) as img:
                w, h = img.size
        except OSError:
            issues.append(_err(file, where, "image_files", f"không đọc được PNG: {name}"))
            continue
        if w < MIN_IMAGE_W or h < MIN_IMAGE_H:
            issues.append(_err(file, where, "image_files", f"{name} kích thước {w}x{h} quá nhỏ"))
    return issues


# --- Đọc file và chạy kiểm tra -------------------------------------------------


def load_jsonl(path: Path) -> tuple[list[tuple[str, dict[str, Any]]], list[Issue]]:
    records: list[tuple[str, dict[str, Any]]] = []
    issues: list[Issue] = []
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            rec = json.loads(line)
        except json.JSONDecodeError as exc:
            issues.append(_err(path.name, f"dòng {lineno}", "-", f"JSON lỗi: {exc.msg}"))
            continue
        if isinstance(rec, dict):
            records.append((path.name, rec))
        else:
            issues.append(_err(path.name, f"dòng {lineno}", "-", "phải là object JSON"))
    return records, issues


def run_checks(
    *,
    taxonomy_path: Path,
    campaigns_path: Path,
    blocklist_path: Path,
    eval_dirs: dict[str, Path],
    images_dir: Path | None,
    require_reviewed: bool = False,
) -> list[Issue]:
    issues: list[Issue] = []
    taxonomy = json.loads(taxonomy_path.read_text(encoding="utf-8-sig"))
    campaigns = json.loads(campaigns_path.read_text(encoding="utf-8-sig"))
    blocklist = json.loads(blocklist_path.read_text(encoding="utf-8-sig"))
    issues.extend(validate_taxonomy(taxonomy, taxonomy_path.name))
    issues.extend(validate_campaigns(campaigns, campaigns_path.name))
    campaign_ids = set(approved_campaigns(campaigns))
    bl_issues, fixture = validate_blocklist(blocklist, campaign_ids, blocklist_path.name)
    issues.extend(bl_issues)
    records: dict[str, list[tuple[str, dict[str, Any]]]] = {}
    for split, directory in eval_dirs.items():
        records[split] = []
        for path in sorted(directory.glob("*.jsonl")):
            recs, load_issues = load_jsonl(path)
            records[split].extend(recs)
            issues.extend(load_issues)
    issues.extend(
        validate_eval(records, campaigns, fixture, images_dir, require_reviewed=require_reviewed)
    )
    return issues


def main(argv: list[str] | None = None) -> int:
    base = REPO_ROOT / "data" / "sample"
    parser = argparse.ArgumentParser(description="Kiểm tra bộ dữ liệu mẫu B-05.")
    parser.add_argument(
        "--require-reviewed", action="store_true", help="Mọi mẫu phải reviewed=true."
    )
    args = parser.parse_args(argv)
    # Console Windows có thể dùng cp1252. Ép UTF-8 để báo cáo tiếng Việt không làm hỏng kết quả.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stdout)

    issues = run_checks(
        taxonomy_path=base / "campaigns" / "taxonomy.json",
        campaigns_path=base / "campaigns" / "campaigns.sample.json",
        blocklist_path=base / "campaigns" / "blocklist_entities.sample.json",
        eval_dirs={"dev": base / "eval" / "dev", "test": base / "eval" / "test"},
        images_dir=base / "images",
        require_reviewed=args.require_reviewed,
    )
    errors = [i for i in issues if i.level == "error"]
    for issue in issues:
        (logger.error if issue.level == "error" else logger.warning)("%s", issue)
    logger.info("Kết quả: %d lỗi, %d cảnh báo", len(errors), len(issues) - len(errors))
    logger.info("PASS" if not errors else "FAIL")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
