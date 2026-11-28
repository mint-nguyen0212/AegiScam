"""Cấu hình logging. Mỗi dòng log có request_id để nối các dòng cùng một request."""

import logging
from contextvars import ContextVar

request_id_var: ContextVar[str] = ContextVar("request_id", default="-")

_LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s [%(request_id)s] %(message)s"
_configured = False


class RequestIdFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = request_id_var.get()
        return True


def configure_logging(level: int = logging.INFO) -> None:
    """Gắn handler một lần cho logger "app". Gọi lại không thêm handler trùng."""
    global _configured
    if _configured:
        return
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter(_LOG_FORMAT))
    handler.addFilter(RequestIdFilter())
    app_logger = logging.getLogger("app")
    app_logger.addHandler(handler)
    app_logger.setLevel(level)
    _configured = True
