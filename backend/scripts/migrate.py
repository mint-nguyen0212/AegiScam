"""Áp dụng migration SQL lên DATABASE_URL trong backend/.env.

Cách dùng (cwd là thư mục repo):
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\migrate.py --dry-run
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\migrate.py

--dry-run chỉ liệt kê file sẽ áp dụng, không ghi gì vào DB. Chỉ chạy lệnh thật lên DB dùng chung
sau khi PR migration đã được Bro duyệt và merge vào dev (kiro.md §10).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
MIGRATIONS_DIR = BACKEND_DIR / "sql" / "migrations"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Console Windows mặc định cp1252, không in được tiếng Việt. Ép UTF-8.
sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    import psycopg

    from app.core.config import Settings
    from app.services.migrations import apply_migrations, discover_migrations

    parser = argparse.ArgumentParser(description="Áp dụng migration SQL nền tảng.")
    parser.add_argument("--dry-run", action="store_true", help="Chỉ liệt kê, không ghi DB.")
    args = parser.parse_args(argv)

    settings = Settings()
    if settings.DATABASE_URL is None:
        print("DATABASE_URL chưa được cấu hình trong backend/.env", file=sys.stderr)
        return 2

    files = discover_migrations(MIGRATIONS_DIR)
    if not files:
        print("Không có file migration nào trong backend/sql/migrations.")
        return 0

    try:
        with psycopg.connect(settings.DATABASE_URL.get_secret_value(), connect_timeout=15) as conn:
            names = apply_migrations(conn, MIGRATIONS_DIR, dry_run=args.dry_run)
    except psycopg.Error as exc:
        # Không in thông điệp đầy đủ: có thể chứa host hoặc chuỗi kết nối.
        print(f"Lỗi kết nối hoặc SQL: {type(exc).__name__}", file=sys.stderr)
        return 1

    if args.dry_run:
        print(f"[dry-run] Sẽ áp dụng {len(names)} migration:")
    else:
        print(f"Đã áp dụng {len(names)} migration:")
    for name in names:
        print(f"  - {name}")
    if not names:
        print("  (không có migration nào còn thiếu)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
