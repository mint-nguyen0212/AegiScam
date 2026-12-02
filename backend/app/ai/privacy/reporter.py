"""Băm mã người báo cáo (D12). Server chỉ giữ SHA-256 của `reporter_token`, không giữ token thô.

Token do trình duyệt tạo (UUID ngẫu nhiên, lưu localStorage) khi người dùng đồng ý đóng góp. Băm có
pepper `REPORTER_HASH_PEPPER` để không dò ngược được từ bảng băm. Kết quả chỉ dùng để đếm số người
báo cáo khác nhau (ước tính theo thiết bị), không gắn với tài khoản hay IP.
"""

from __future__ import annotations

import hashlib


def hash_reporter_token(token: str, pepper: str | None) -> str:
    """SHA-256 (hex thường, 64 ký tự) của `"{pepper}:{token}"`. Pepper rỗng hoặc None coi như ''."""
    payload = f"{pepper or ''}:{token}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
