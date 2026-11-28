"""Middleware thuần ASGI: gắn request_id và ghi một dòng log cho mỗi request.

Không đọc body và không ghi query string, để không lộ nội dung người dùng hay giá trị Blocklist
(kiro.md §13). Log chỉ có method, path, status, thời lượng và request_id.
"""

import logging
import time
import uuid

from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.errors import internal_error_json
from app.core.logging import request_id_var

request_logger = logging.getLogger("app.request")


class RequestContextMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request_id = str(uuid.uuid4())
        token = request_id_var.set(request_id)
        started = False
        status_code = 500
        start = time.perf_counter()

        async def send_with_request_id(message: Message) -> None:
            nonlocal started, status_code
            if message["type"] == "http.response.start":
                started = True
                status_code = message["status"]
                MutableHeaders(scope=message).append("X-Request-ID", request_id)
            await send(message)

        try:
            await self.app(scope, receive, send_with_request_id)
        except Exception as exc:
            request_logger.error(
                "unhandled_error exc_type=%s method=%s path=%s",
                type(exc).__name__,
                scope["method"],
                scope["path"],
            )
            if started:
                raise
            status_code = 500
            await internal_error_json()(scope, receive, send_with_request_id)
        finally:
            duration_ms = (time.perf_counter() - start) * 1000
            request_logger.info(
                "request method=%s path=%s status=%s duration_ms=%.1f",
                scope["method"],
                scope["path"],
                status_code,
                duration_ms,
            )
            request_id_var.reset(token)
