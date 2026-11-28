"""Xuất OpenAPI của nền tảng ra docs/contracts/openapi.json.

Chạy từ thư mục gốc repo:
    python backend/scripts/export_openapi.py

Dùng app thật (app.main.create_app), nên mọi route đã đăng ký đều được xuất.
Route chưa cài trả 501 vẫn có schema đầy đủ. Không trả dữ liệu giả.
"""

import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_PATH = REPO_ROOT / "docs" / "contracts" / "openapi.json"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from fastapi import FastAPI  # noqa: E402

from app.main import create_app  # noqa: E402


def build_app() -> FastAPI:
    return create_app()


def main() -> None:
    schema = build_app().openapi()
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(
        json.dumps(schema, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Exported {OUTPUT_PATH.relative_to(REPO_ROOT)} with {len(schema['paths'])} paths")


if __name__ == "__main__":
    main()
