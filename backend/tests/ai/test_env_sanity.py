"""Kiểm tra môi trường AI: thư viện import được và marker pytest đã đăng ký."""

import importlib
import os

import pytest

PROVIDER_CREDENTIAL_ENV = (
    "GEMINI_API_KEY",
    "GEMINI_EMBED_API_KEY",
    "BEDROCK_PROXY_URL",
    "BEDROCK_PROXY_SECRET",
)

AI_PACKAGES = [
    "boto3",
    "botocore",
    "google.genai",
    "PIL",
    "numpy",
    "httpx",
    "tenacity",
    "pydantic",
]


@pytest.mark.parametrize("module_name", AI_PACKAGES)
def test_ai_package_importable(module_name: str) -> None:
    importlib.import_module(module_name)


def test_bedrock_and_integration_markers_registered(pytestconfig: pytest.Config) -> None:
    markers = pytestconfig.getini("markers")
    assert any(m.startswith("bedrock:") for m in markers)
    assert any(m.startswith("integration:") for m in markers)


def test_tests_run_in_stub_mode_without_provider_credentials() -> None:
    assert os.environ.get("AI_MODE") == "stub"
    for name in PROVIDER_CREDENTIAL_ENV:
        assert name not in os.environ
