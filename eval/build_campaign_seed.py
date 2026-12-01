"""Sinh backend/sql/seeds/campaigns_seed.json từ campaigns.sample.json (B-09, bước 6).

Chạy tay, không chạy trong CI, từ thư mục gốc repo. Cần VOYAGE_API_KEY trong file .env:
    python eval/build_campaign_seed.py --env-file "<đường dẫn backend/.env>"

Quy tắc:
- Embedding bằng VoyageEmbedder (voyage-4-lite, 1024 chiều). Văn bản đã che số, không giữ
  thực thể nào (kiro.md §12).
- Chỉ ghi file khi mọi bước thành công. Lỗi giữa chừng thì không để lại file dở.
- Mọi bản ghi có is_sample=true (kiro.md D9).
- Đúng một campaign cố ý dưới K_MIN người báo cáo độc lập, để kiểm thử ẩn số liệu. Các
  campaign còn lại đều đạt K_MIN (kiro.md §4 mục 10).
- Không in nội dung campaign hay vector. Chỉ in số lượng và tên model.
- Đổi model hoặc provider embedding thì chạy lại script và nạp lại seed (báo Teammate).
"""

# ruff: noqa: E402
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from datetime import date
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = REPO_ROOT / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.ai.matching.embedding_text import campaign_embedding_text
from app.ai.providers.config import AIProviderSettings
from app.ai.providers.errors import ProviderError
from app.ai.providers.voyage import VoyageEmbedder

SOURCE_PATH = REPO_ROOT / "data" / "sample" / "campaigns" / "campaigns.sample.json"
BLOCKLIST_PATH = REPO_ROOT / "data" / "sample" / "campaigns" / "blocklist_entities.sample.json"
OUTPUT_PATH = REPO_ROOT / "backend" / "sql" / "seeds" / "campaigns_seed.json"

K_MIN = 5
HIDDEN_CAMPAIGN_ID = "ho-tro-hoan-tien-gia"
# Số người báo cáo độc lập giả lập cho từng campaign (is_sample=true). Campaign ẩn cố ý dưới K_MIN.
DISTINCT_REPORTERS: dict[str, int] = {
    "cv-don-hang-nhanh": 11,
    "bank-xac-minh-tai-khoan": 9,
    "dau-tu-sinh-loi-24h": 12,
    "vay-nhanh-khong-the-chap": 10,
    "nhan-qua-trung-thuong": 8,
    "xac-minh-tai-khoan-online": 15,
    HIDDEN_CAMPAIGN_ID: 3,
    "bank-canh-bao-giao-dich": 14,
}


def build_rows(campaigns: list[dict[str, Any]], blocklist: list[dict[str, Any]]) -> list[dict]:
    """Ghép trường campaign theo yêu cầu của T-10.

    `report_count` lấy tổng từ Blocklist giả lập. `distinct_reporters` lấy từ bảng cố định.
    """
    rows: list[dict] = []
    for item in campaigns:
        campaign_id = item["id"]
        dates = sorted(str(entry["date"]) for entry in item.get("timeline", []))
        report_count = sum(
            int(entry["report_count"])
            for entry in blocklist
            if entry.get("campaign_id") == campaign_id
        )
        rows.append(
            {
                "id": campaign_id,
                "title": item["title"],
                "scenario_family": item["scenario_family"],
                "summary": item["summary"],
                "status": item["status"],
                "requested_actions": item.get("requested_actions", []),
                "psychological_tactics": item.get("psychological_tactics", []),
                "indicators": item.get("indicators", []),
                "timeline": item.get("timeline", []),
                "audience_groups": item.get("audience_groups", []),
                "first_seen": f"{dates[0]}T00:00:00+07:00" if dates else None,
                "last_seen": f"{dates[-1]}T00:00:00+07:00" if dates else None,
                "report_count": report_count,
                "distinct_reporters": DISTINCT_REPORTERS[campaign_id],
                "is_sample": True,
            }
        )
    return rows


def validate_rows(rows: list[dict[str, Any]]) -> None:
    """Kiểm tra quy tắc k ≥ 5 và trạng thái. Ném ValueError nếu vi phạm."""
    ids = [row["id"] for row in rows]
    if len(set(ids)) != len(ids):
        raise ValueError("campaign_id bị trùng")
    hidden = [row for row in rows if row["distinct_reporters"] < K_MIN]
    if [row["id"] for row in hidden] != [HIDDEN_CAMPAIGN_ID]:
        raise ValueError("chỉ được có đúng một campaign cố ý dưới K_MIN, là campaign ẩn")
    for row in rows:
        if row["status"] != "approved":
            raise ValueError("seed chỉ chứa campaign đã duyệt")
        if row["is_sample"] is not True:
            raise ValueError("mọi bản ghi seed phải có is_sample=true")
        if row["distinct_reporters"] > row["report_count"]:
            raise ValueError("distinct_reporters không được lớn hơn report_count")


async def embed_rows(
    rows: list[dict[str, Any]],
    *,
    api_key: str,
    model_id: str,
) -> list[dict[str, Any]]:
    embedder = VoyageEmbedder(api_key=api_key, model_id=model_id)
    texts = [
        campaign_embedding_text(
            scenario=row["scenario_family"],
            summary=row["summary"],
            tactics=row["psychological_tactics"],
            actions=row["requested_actions"],
        )
        for row in rows
    ]
    try:
        vectors = await embedder.embed(texts)
    finally:
        await embedder.aclose()
    if len(vectors) != len(rows):
        raise RuntimeError("số vector embedding không khớp số campaign")
    return [
        {
            "campaign_id": row["id"],
            "model": embedder.embedding_model,
            "dim": embedder.embedding_dim,
            "vector": [round(x, 6) for x in vector],
        }
        for row, vector in zip(rows, vectors, strict=True)
    ]


def render(campaigns: list[dict[str, Any]], embeddings: list[dict[str, Any]]) -> str:
    """Ghi JSON hợp lệ, mỗi campaign và mỗi vector một dòng để diff đọc được."""
    lines = ["{", '  "campaigns": [']
    for index, row in enumerate(campaigns):
        comma = "," if index < len(campaigns) - 1 else ""
        lines.append(f"    {json.dumps(row, ensure_ascii=False)}{comma}")
    lines.append("  ],")
    lines.append('  "embeddings": [')
    for index, item in enumerate(embeddings):
        comma = "," if index < len(embeddings) - 1 else ""
        lines.append(f"    {json.dumps(item, ensure_ascii=False)}{comma}")
    lines.append("  ]")
    lines.append("}")
    return "\n".join(lines) + "\n"


def write_atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(text, encoding="utf-8", newline="\n")
    os.replace(temp, path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Sinh seed campaign và embedding (B-09).")
    parser.add_argument("--env-file", default="", help="File .env chứa VOYAGE_API_KEY.")
    args = parser.parse_args(argv)

    env_file = Path(args.env_file) if args.env_file else BACKEND_DIR / ".env"
    settings = AIProviderSettings(_env_file=env_file)
    key = settings.VOYAGE_API_KEY.get_secret_value() if settings.VOYAGE_API_KEY else ""
    if not key:
        print("Thiếu VOYAGE_API_KEY trong file .env. Không ghi seed.")
        return 1

    campaigns_src = json.loads(SOURCE_PATH.read_text(encoding="utf-8"))
    blocklist = json.loads(BLOCKLIST_PATH.read_text(encoding="utf-8"))
    rows = build_rows(campaigns_src, blocklist)
    try:
        validate_rows(rows)
    except ValueError as exc:
        print(f"Dữ liệu seed không hợp lệ: {exc}")
        return 1

    try:
        embeddings = asyncio.run(embed_rows(rows, api_key=key, model_id=settings.VOYAGE_MODEL_ID))
    except ProviderError as exc:
        print(f"Embedding lỗi ({type(exc).__name__}). Không ghi seed.")
        return 1

    write_atomic(OUTPUT_PATH, render(rows, embeddings))
    hidden = sum(1 for row in rows if row["distinct_reporters"] < K_MIN)
    print(
        f"Đã ghi {OUTPUT_PATH.name}: {len(rows)} campaign, {len(embeddings)} embedding, "
        f"model={settings.VOYAGE_MODEL_ID}, dim={embeddings[0]['dim']}, "
        f"campaign dưới k={hidden}, ngày {date.today().isoformat()}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
