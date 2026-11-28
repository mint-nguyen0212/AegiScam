"""_include_optional_routers: bỏ qua module chưa có, báo lỗi mọi lỗi khác (T-03 mục 5)."""

import importlib
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.main import _include_optional_routers


@pytest.fixture
def module_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.syspath_prepend(str(tmp_path))
    importlib.invalidate_caches()
    return tmp_path


def _served_paths(app: FastAPI) -> set[str]:
    # FastAPI gom router đã include thành _IncludedRouter. Đường dẫn thật nằm trong OpenAPI.
    return set(app.openapi()["paths"])


def test_missing_module_is_skipped() -> None:
    app = FastAPI()
    before = len(app.routes)
    _include_optional_routers(app, ("app.api.does_not_exist_yet",))
    assert len(app.routes) == before


def test_existing_module_router_is_included(module_dir: Path) -> None:
    (module_dir / "fake_ok_router_mod.py").write_text(
        "from fastapi import APIRouter\n"
        "router = APIRouter()\n"
        "@router.get('/__fake/ok')\n"
        "async def ok():\n"
        "    return {}\n",
        encoding="utf-8",
    )
    app = FastAPI()
    _include_optional_routers(app, ("fake_ok_router_mod",))
    assert "/__fake/ok" in _served_paths(app)
    assert TestClient(app).get("/__fake/ok").status_code == 200


def test_syntax_error_in_module_is_raised(module_dir: Path) -> None:
    (module_dir / "fake_bad_syntax_mod.py").write_text("def (:\n", encoding="utf-8")
    with pytest.raises(SyntaxError):
        _include_optional_routers(FastAPI(), ("fake_bad_syntax_mod",))


def test_missing_dependency_inside_module_is_raised(module_dir: Path) -> None:
    (module_dir / "fake_missing_dep_mod.py").write_text(
        "import pkg_that_is_not_installed_xyz\nrouter = None\n", encoding="utf-8"
    )
    with pytest.raises(ModuleNotFoundError) as info:
        _include_optional_routers(FastAPI(), ("fake_missing_dep_mod",))
    assert info.value.name == "pkg_that_is_not_installed_xyz"


def test_module_without_router_is_an_error(module_dir: Path) -> None:
    (module_dir / "fake_no_router_mod.py").write_text("VALUE = 1\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="phải export biến router"):
        _include_optional_routers(FastAPI(), ("fake_no_router_mod",))
