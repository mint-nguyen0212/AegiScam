"""Cấu hình nền tảng đọc từ biến môi trường và backend/.env (kiro.md §15).

Biến AI do Bro quản lý riêng trong app/ai/providers/config.py.
"""

from pathlib import Path
from typing import Any, Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]

_BLANK_AS_NONE_FIELDS = (
    "DATABASE_URL",
    "SUPABASE_URL",
    "SUPABASE_SERVICE_ROLE_KEY",
    "REPORTER_HASH_PEPPER",
)


class Settings(BaseSettings):
    ASSISTANT_RAG_ENABLED: bool = False
    ASSISTANT_RAG_MODE: Literal["m0_v2", "full", "m1", "m2", "m2_c"] = "m2"
    KNOWLEDGE_INDEX_VERSION: str = Field(default="kb-v1", pattern=r"^[a-z0-9-]+$")
    KNOWLEDGE_TOP_K: int = Field(default=5, ge=1, le=5)
    KNOWLEDGE_CAMPAIGN_LAMBDA: float = Field(default=0.02, ge=0, le=0.15)
    KNOWLEDGE_RETRIEVAL_TIMEOUT_SECONDS: float = Field(default=5, gt=0, le=20)

    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")

    APP_ENV: str = "local"
    AI_MODE: Literal["stub", "real"] = "stub"
    DATABASE_URL: SecretStr | None = None
    SUPABASE_URL: str | None = None
    SUPABASE_SERVICE_ROLE_KEY: SecretStr | None = None
    SUPABASE_STORAGE_BUCKET: str = "evidence"
    SIGNED_URL_TTL_SECONDS: int = Field(default=300, ge=1)
    # Nguồn thống kê bản đồ Ổ dịch (D12): "sample" chỉ đọc hàng is_sample=true, "live" chỉ đọc
    # hàng thật. Không bao giờ trộn hai nguồn.
    OUTBREAK_STATS_SOURCE: Literal["sample", "live"] = "sample"
    # Muối tùy chọn khi băm reporter_token (SHA-256). Đổi giá trị này làm mất khả năng khử trùng.
    REPORTER_HASH_PEPPER: SecretStr | None = None
    # Danh sách origin, ngăn cách bằng dấu phẩy. Dùng str để tắt cơ chế parse JSON mặc định.
    CORS_ORIGINS: str = "http://localhost:5173"

    @field_validator(*_BLANK_AS_NONE_FIELDS, mode="before")
    @classmethod
    def _blank_as_none(cls, value: Any) -> Any:
        # .env.example để trống các khóa. Coi chuỗi rỗng là "chưa cấu hình".
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]
