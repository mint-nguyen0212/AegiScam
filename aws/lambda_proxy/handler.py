"""Lambda Function URL `aegis-bedrock-proxy`: chuyển lời gọi Converse của Bedrock cho backend.

Vùng chung (kiro.md §10). Hai thao tác được phép: `extract_json` và `chat`. Không có route
embedding, vì embedding dùng Voyage. Không log body, nội dung, hay kết quả. Chỉ log thao tác,
mã trạng thái và thời lượng.

Biến môi trường (đặt trong cấu hình Lambda, không đặt ở Render):
- AEGIS_KEY: khóa chung với BEDROCK_PROXY_SECRET của backend. Bắt buộc.
- BEDROCK_VISION_MODEL_ID: inference profile cho đầu vào có ảnh. Bắt buộc.
- BEDROCK_TEXT_MODEL_ID: inference profile cho đầu vào chỉ có chữ. Bắt buộc.
- BEDROCK_GUARDRAIL_ID, BEDROCK_GUARDRAIL_VERSION: tùy chọn, bật khi cả hai có giá trị.
- AWS_REGION: Lambda tự đặt, không đặt tay (kiro.md §15 ghi nhầm là biến cấu hình).
"""

import base64
import binascii
import hmac
import json
import logging
import os
import re
import time
from typing import Any

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError, ConnectTimeoutError, ReadTimeoutError

# Logger có tên riêng, không đổi root logger. Đổi root logger khi import sẽ làm lộ log của httpx và
# của các module khác (test_middleware_logging đã bắt được lỗi này).
logger = logging.getLogger("aegis.bedrock_proxy")
logger.setLevel(logging.INFO)

MAX_BODY_BYTES = 6 * 1024 * 1024  # Giới hạn payload đồng bộ của Function URL
MAX_IMAGES = 6
MAX_TEXT_CHARS = 20000
MAX_SYSTEM_CHARS = 20000
MAX_CHAT_MESSAGES = 40
MAX_CHAT_CHARS = 5000
TOOL_NAME = "emit_result"
ALLOWED_IMAGE_FORMATS = {"image/jpeg": "jpeg", "image/png": "png", "image/webp": "webp"}

_CLOSING_TAG = re.compile(r"</?\s*untrusted_content\s*>", re.IGNORECASE)

_client: Any = None


def set_client_for_tests(client: Any) -> None:
    """Gắn client giả khi test. Production không gọi hàm này."""
    global _client
    _client = client


def _bedrock() -> Any:
    global _client
    if _client is None:
        _client = boto3.client(
            "bedrock-runtime",
            region_name=os.environ.get("AWS_REGION", "ap-southeast-1"),
            config=Config(
                connect_timeout=5,
                read_timeout=20,
                retries={"max_attempts": 2, "mode": "standard"},
            ),
        )
    return _client


def _response(status: int, body: dict[str, Any]) -> dict[str, Any]:
    return {
        "statusCode": status,
        "headers": {"content-type": "application/json"},
        "body": json.dumps(body, ensure_ascii=False),
    }


def _error(status: int, code: str, message: str) -> dict[str, Any]:
    return _response(status, {"error": {"code": code, "message": message}})


def _wrap_untrusted(text: str) -> str:
    neutral = _CLOSING_TAG.sub("[untrusted_content]", text)
    return f"<untrusted_content>\n{neutral}\n</untrusted_content>"


def _sniff_mime(data: bytes) -> str | None:
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def _guardrail_config() -> dict[str, Any] | None:
    guardrail_id = os.environ.get("BEDROCK_GUARDRAIL_ID", "")
    guardrail_version = os.environ.get("BEDROCK_GUARDRAIL_VERSION", "")
    if not guardrail_id or not guardrail_version:
        return None
    return {
        "guardrailIdentifier": guardrail_id,
        "guardrailVersion": guardrail_version,
        "trace": "disabled",
    }


def _parse_images(raw_images: Any) -> list[dict[str, Any]] | str:
    """Trả danh sách ảnh đã giải mã, hoặc mã lỗi dạng chuỗi nếu dữ liệu không hợp lệ."""
    if not isinstance(raw_images, list) or len(raw_images) > MAX_IMAGES:
        return "invalid_images"
    images: list[dict[str, Any]] = []
    for item in raw_images:
        if not isinstance(item, dict):
            return "invalid_images"
        fmt = ALLOWED_IMAGE_FORMATS.get(item.get("mime", ""))
        if fmt is None or not isinstance(item.get("data"), str):
            return "invalid_images"
        try:
            raw = base64.b64decode(item["data"], validate=True)
        except (binascii.Error, ValueError):
            return "invalid_images"
        if _sniff_mime(raw) != item["mime"]:
            return "image_mime_mismatch"
        images.append({"format": fmt, "source": {"bytes": raw}})
    return images


def _find_tool_input(response: dict[str, Any]) -> dict[str, Any] | None:
    blocks = response.get("output", {}).get("message", {}).get("content", [])
    for block in blocks:
        tool_use = block.get("toolUse")
        if tool_use and tool_use.get("name") == TOOL_NAME:
            tool_input = tool_use.get("input")
            if isinstance(tool_input, dict):
                return tool_input
    return None


def _extract(body: dict[str, Any]) -> dict[str, Any]:
    system = body.get("system")
    text = body.get("text")
    schema = body.get("schema")
    if not isinstance(system, str) or not system or len(system) > MAX_SYSTEM_CHARS:
        return _error(400, "invalid_system", "Thiếu hoặc quá dài system prompt")
    if text is not None and (not isinstance(text, str) or len(text) > MAX_TEXT_CHARS):
        return _error(400, "invalid_text", "Văn bản không hợp lệ hoặc quá dài")
    if not isinstance(schema, dict):
        return _error(400, "invalid_schema", "Thiếu JSON schema")
    images = _parse_images(body.get("images", []))
    if isinstance(images, str):
        return _error(400, images, "Ảnh không hợp lệ")

    content: list[dict[str, Any]] = []
    if text:
        content.append({"text": _wrap_untrusted(text)})
    content.extend({"image": image} for image in images)
    if not content:
        return _error(400, "empty_input", "Không có văn bản hoặc ảnh")

    request: dict[str, Any] = {
        "modelId": _model_for(has_images=bool(images)),
        "system": [{"text": system}],
        "messages": [{"role": "user", "content": content}],
        "inferenceConfig": {"maxTokens": 1024, "temperature": 0.0},
        "toolConfig": {
            "tools": [
                {
                    "toolSpec": {
                        "name": TOOL_NAME,
                        "description": "Trả kết quả phân tích theo schema",
                        "inputSchema": {"json": schema},
                    }
                }
            ],
            "toolChoice": {"tool": {"name": TOOL_NAME}},
        },
    }
    guardrail = _guardrail_config()
    if guardrail:
        request["guardrailConfig"] = guardrail

    response = _bedrock().converse(**request)
    tool_input = _find_tool_input(response)
    if tool_input is None:
        return _error(422, "no_tool_output", "Bedrock không trả về kết quả theo schema")
    return _response(200, {"result": tool_input})


def _chat(body: dict[str, Any]) -> dict[str, Any]:
    system = body.get("system")
    messages = body.get("messages")
    if not isinstance(system, str) or not system or len(system) > MAX_SYSTEM_CHARS:
        return _error(400, "invalid_system", "Thiếu hoặc quá dài system prompt")
    if not isinstance(messages, list) or not messages or len(messages) > MAX_CHAT_MESSAGES:
        return _error(400, "invalid_messages", "Danh sách tin nhắn không hợp lệ")

    converse_messages: list[dict[str, Any]] = []
    for message in messages:
        if not isinstance(message, dict):
            return _error(400, "invalid_messages", "Danh sách tin nhắn không hợp lệ")
        role = message.get("role")
        content = message.get("content")
        if role not in ("user", "assistant") or not isinstance(content, str):
            return _error(400, "invalid_messages", "Danh sách tin nhắn không hợp lệ")
        if not content or len(content) > MAX_CHAT_CHARS:
            return _error(400, "invalid_messages", "Tin nhắn rỗng hoặc quá dài")
        converse_messages.append({"role": role, "content": [{"text": content}]})

    request: dict[str, Any] = {
        "modelId": _model_for(has_images=False),
        "system": [{"text": system}],
        "messages": converse_messages,
        "inferenceConfig": {"maxTokens": 1024, "temperature": 0.2},
    }
    guardrail = _guardrail_config()
    if guardrail:
        request["guardrailConfig"] = guardrail

    response = _bedrock().converse(**request)
    blocks = response.get("output", {}).get("message", {}).get("content", [])
    reply = "".join(block.get("text", "") for block in blocks)
    if not reply:
        return _error(422, "empty_reply", "Bedrock trả về rỗng")
    return _response(200, {"result": reply})


def _model_for(*, has_images: bool) -> str:
    env_name = "BEDROCK_VISION_MODEL_ID" if has_images else "BEDROCK_TEXT_MODEL_ID"
    return os.environ[env_name]


def _map_client_error(exc: ClientError) -> dict[str, Any]:
    code = exc.response.get("Error", {}).get("Code", "")
    if code == "ThrottlingException":
        return _error(429, "bedrock_throttled", "Bedrock bị giới hạn tốc độ")
    if code == "ModelTimeoutException":
        return _error(504, "bedrock_timeout", "Bedrock quá thời gian chờ")
    if code in {
        "ServiceUnavailableException",
        "ModelNotReadyException",
        "ModelErrorException",
        "InternalServerException",
    }:
        return _error(503, "bedrock_unavailable", "Bedrock tạm thời không khả dụng")
    if code == "ValidationException":
        # Yêu cầu sai hoặc nội dung vượt giới hạn. Không chuyển dự phòng, tránh gửi lại đi nơi khác.
        return _error(422, "bedrock_validation", "Bedrock từ chối yêu cầu")
    if code == "AccessDeniedException":
        return _error(502, "bedrock_access_denied", "Tài khoản Bedrock chưa được phép gọi model")
    return _error(502, "bedrock_error", "Bedrock trả lỗi")


def _header(event: dict[str, Any], name: str) -> str:
    headers = event.get("headers") or {}
    for key, value in headers.items():
        if key.lower() == name:
            return value or ""
    return ""


def _body_bytes(event: dict[str, Any]) -> bytes:
    raw = event.get("body") or ""
    if event.get("isBase64Encoded"):
        return base64.b64decode(raw)
    return raw.encode("utf-8")


def handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    started = time.perf_counter()
    operation = "unknown"
    status = 500
    try:
        expected = os.environ.get("AEGIS_KEY", "")
        if not expected:
            logger.error("AEGIS_KEY chưa được cấu hình")
            return _error(500, "proxy_not_configured", "Proxy chưa được cấu hình")

        supplied = _header(event, "x-aegis-key")
        if not hmac.compare_digest(supplied.encode("utf-8"), expected.encode("utf-8")):
            status = 401
            return _error(401, "unauthorized", "Khóa không hợp lệ")

        method = (event.get("requestContext", {}).get("http", {}) or {}).get("method", "")
        if method != "POST":
            status = 405
            return _error(405, "method_not_allowed", "Chỉ nhận POST")

        raw = _body_bytes(event)
        if len(raw) > MAX_BODY_BYTES:
            status = 413
            return _error(413, "payload_too_large", "Yêu cầu quá lớn")
        try:
            body = json.loads(raw)
        except ValueError:
            status = 400
            return _error(400, "invalid_json", "Nội dung không phải JSON")
        if not isinstance(body, dict):
            status = 400
            return _error(400, "invalid_json", "Nội dung phải là object JSON")

        operation = str(body.get("operation", ""))
        if operation == "extract_json":
            result = _extract(body)
        elif operation == "chat":
            result = _chat(body)
        else:
            result = _error(400, "unknown_operation", "Thao tác không được hỗ trợ")
        status = result["statusCode"]
        return result
    except ClientError as exc:
        result = _map_client_error(exc)
        status = result["statusCode"]
        return result
    except (ReadTimeoutError, ConnectTimeoutError):
        status = 504
        return _error(504, "bedrock_timeout", "Bedrock quá thời gian chờ")
    except Exception as exc:  # noqa: BLE001 - thông điệp lỗi có thể chứa nội dung, không ghi
        logger.error("lỗi không xác định: %s", type(exc).__name__)
        status = 500
        return _error(500, "internal_error", "Lỗi nội bộ của proxy")
    finally:
        logger.info(
            "op=%s status=%d ms=%d",
            operation,
            status,
            int((time.perf_counter() - started) * 1000),
        )
