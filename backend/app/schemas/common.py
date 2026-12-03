"""Kiểu dùng chung cho mọi response của nền tảng (Teammate sở hữu).

Nguồn: kiro.md §8 và docs/tasks/TEAMMATE_TASKS.md T-02.
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

# Khoảng thời gian thống kê. Phải khớp `Period` của Bro trong schemas/contribution.py.
Period = Literal["7d", "30d", "90d", "all"]


class Page[T](BaseModel):
    """Trang kết quả có phân trang."""

    model_config = ConfigDict(extra="forbid")

    items: list[T]
    total: int = Field(ge=0)
    page: int = Field(ge=1)
    page_size: int = Field(ge=1, le=100)
