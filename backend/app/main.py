"""Ứng dụng FastAPI: middleware, handler lỗi, router (kiro.md §6, T-03).

Chạy: uvicorn app.main:app --reload --port 8000 (cwd backend).
"""

import importlib

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api import blocklist, health, knowledge, outbreaks, reports
from app.core.deps import get_settings
from app.core.errors import (
    AppError,
    app_error_handler,
    http_exception_handler,
    validation_exception_handler,
)
from app.core.logging import configure_logging
from app.core.middleware import RequestContextMiddleware

# Router của Bro được gắn tự động khi module tồn tại, nên main.py không cần sửa khi B-10/B-11 xong.
OPTIONAL_ROUTER_MODULES: tuple[str, ...] = ("app.api.assistant", "app.api.contribution")


def _include_optional_routers(
    app: FastAPI, module_names: tuple[str, ...] = OPTIONAL_ROUTER_MODULES
) -> None:
    for name in module_names:
        try:
            module = importlib.import_module(name)
        except ModuleNotFoundError as exc:
            # Chỉ bỏ qua khi đúng module đó chưa có. Thiếu dependency bên trong thì báo lỗi.
            if exc.name == name:
                continue
            raise
        router = getattr(module, "router", None)
        if router is None:
            raise RuntimeError(f"{name} phải export biến router")
        app.include_router(router)


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging()
    if settings.ASSISTANT_RAG_ENABLED and settings.AI_MODE == "real":
        from app.ai.retrieval.service import preload

        preload(settings.KNOWLEDGE_INDEX_VERSION)

    app = FastAPI(title="AegiScam API", version="0.1.0")
    # Middleware được thêm sau sẽ bọc ngoài. RequestContextMiddleware thêm cuối nên ngoài cùng.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "Accept"],
    )
    app.add_middleware(RequestContextMiddleware)

    app.add_exception_handler(AppError, app_error_handler)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)

    for module in (health, reports, blocklist, outbreaks, knowledge):
        app.include_router(module.router)
    _include_optional_routers(app)
    return app


app = create_app()
