"""Cấu hình provider đọc từ biến môi trường (kiro.md §15).

Tên biến khớp `.env.example`. Khóa là `SecretStr`, không bao giờ in ra log.
"""

from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class AIProviderSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    AI_PROVIDER: Literal["bedrock", "gemini", "openrouter"] = "bedrock"
    # Chuỗi rỗng nghĩa là không có provider dự phòng. Bản deploy để rỗng (kiro.md §12).
    AI_FALLBACK_PROVIDER: Literal["", "bedrock", "gemini", "openrouter"] = ""

    BEDROCK_PROXY_URL: str = ""
    BEDROCK_PROXY_SECRET: SecretStr | None = None
    BEDROCK_DAILY_CALL_LIMIT: int = 200

    GEMINI_API_KEY: SecretStr | None = None
    GEMINI_MODEL_ID: str = "gemini-3.5-flash-lite"
    OPENROUTER_API_KEY: SecretStr | None = None
    OPENROUTER_MODEL_ID: str = "google/gemini-3.1-flash-lite"
    OPENROUTER_FALLBACK_MODEL_ID: str = "mistralai/mistral-small-3.2-24b-instruct"

    VOYAGE_API_KEY: SecretStr | None = None
    VOYAGE_MODEL_ID: str = "voyage-4-lite"
