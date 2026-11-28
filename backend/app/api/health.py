"""GET /health: trạng thái ứng dụng và kết nối DB. Trả 503 khi DB không truy cập được."""

from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from app.core.config import Settings
from app.core.deps import get_database_ok, get_settings

router = APIRouter(tags=["platform"])


@router.get(
    "/health",
    responses={503: {"description": "Không truy cập được cơ sở dữ liệu"}},
)
async def health(
    settings: Annotated[Settings, Depends(get_settings)],
    db_ok: Annotated[bool, Depends(get_database_ok)],
) -> JSONResponse:
    body = {
        "status": "ok" if db_ok else "error",
        "ai_mode": settings.AI_MODE,
        "db": "ok" if db_ok else "down",
    }
    return JSONResponse(status_code=200 if db_ok else 503, content=body)
