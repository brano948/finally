"""Static frontend serving and the index fallback (UI-01)."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


def static_client(tmp_path, monkeypatch):
    """Build the app over a static tree holding index.html; returns an unentered TestClient."""
    static = tmp_path / "static"
    static.mkdir(exist_ok=True)
    (static / "index.html").write_text("<html>FinAlly</html>")
    monkeypatch.setenv("STATIC_DIR", str(static))
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    return TestClient(create_app())


def test_root_serves_index_html(tmp_path, monkeypatch):
    with static_client(tmp_path, monkeypatch) as c:
        response = c.get("/")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert "FinAlly" in response.text


def test_head_root_returns_empty_body(tmp_path, monkeypatch):
    with static_client(tmp_path, monkeypatch) as c:
        response = c.head("/")
    assert response.status_code == 200
    assert response.content == b""


def test_unknown_path_serves_index(tmp_path, monkeypatch):
    with static_client(tmp_path, monkeypatch) as c:
        response = c.get("/x/y")
    assert response.status_code == 200
    assert "FinAlly" in response.text


def test_existing_file_served_exactly(tmp_path, monkeypatch):
    (tmp_path / "static").mkdir()
    (tmp_path / "static" / "asset.txt").write_bytes(b"asset-bytes")
    with static_client(tmp_path, monkeypatch) as c:
        response = c.get("/asset.txt")
    assert response.status_code == 200
    assert response.content == b"asset-bytes"


def test_unknown_api_path_keeps_json_404(tmp_path, monkeypatch):
    with static_client(tmp_path, monkeypatch) as c:
        response = c.get("/api/nope")
    assert response.status_code == 404
    assert response.json()["error"] == "not_found"


def test_bare_api_path_keeps_json_404(tmp_path, monkeypatch):
    with static_client(tmp_path, monkeypatch) as c:
        response = c.get("/api")
    assert response.status_code == 404
    assert response.json()["error"] == "not_found"


def test_api_wrong_method_keeps_json_405(tmp_path, monkeypatch):
    with static_client(tmp_path, monkeypatch) as c:
        response = c.get("/api/portfolio/trade")
    assert response.status_code == 405
    assert response.json()["error"] == "method_not_allowed"


def test_post_unknown_path_is_json_404(tmp_path, monkeypatch):
    with static_client(tmp_path, monkeypatch) as c:
        response = c.post("/nope")
    assert response.status_code == 404
    assert response.json()["error"] == "not_found"


def test_traversal_returns_index_not_secret(tmp_path, monkeypatch):
    (tmp_path / "secret.txt").write_text("TOP-SECRET")
    with static_client(tmp_path, monkeypatch) as c:
        response = c.get("/%2e%2e/secret.txt")
    assert response.status_code == 200
    assert "FinAlly" in response.text
    assert "TOP-SECRET" not in response.text


def test_concurrent_fallback_requests(tmp_path, monkeypatch):
    with static_client(tmp_path, monkeypatch) as c:
        with ThreadPoolExecutor(max_workers=16) as pool:
            responses = list(pool.map(lambda i: c.get(f"/deep/path/{i}"), range(16)))
    assert [r.status_code for r in responses] == [200] * 16
    assert all("FinAlly" in r.text for r in responses)


def test_missing_static_dir_gives_json_404(tmp_path, monkeypatch):
    monkeypatch.setenv("STATIC_DIR", str(tmp_path / "missing"))
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    with TestClient(create_app()) as c:
        response = c.get("/")
    assert response.status_code == 404
    assert response.json()["error"] == "not_found"


@pytest.mark.parametrize("path", ["/%00", "/foo%00.js"])
def test_nul_byte_path_serves_index(tmp_path, monkeypatch, path):
    with static_client(tmp_path, monkeypatch) as c:
        response = c.get(path)
    assert response.status_code == 200
    assert "FinAlly" in response.text


def test_nul_byte_api_path_keeps_json_404(tmp_path, monkeypatch):
    with static_client(tmp_path, monkeypatch) as c:
        response = c.get("/api/%00")
    assert response.status_code == 404
    assert response.json()["error"] == "not_found"


@pytest.mark.parametrize("path", ["/" + "a" * 300, "/" + "/".join(["a" * 200] * 25)])
def test_overlong_path_serves_index(tmp_path, monkeypatch, path):
    with static_client(tmp_path, monkeypatch) as c:
        response = c.get(path)
    assert response.status_code == 200
    assert "FinAlly" in response.text


def test_os_error_on_lookup_serves_index(tmp_path, monkeypatch):
    """Linux raises ENAMETOOLONG for a segment over 255 bytes; simulate it on any OS."""
    with static_client(tmp_path, monkeypatch) as c:
        monkeypatch.setattr(
            Path, "resolve", lambda self, *a, **k: (_ for _ in ()).throw(OSError(36, "too long"))
        )
        response = c.get("/" + "a" * 300)
    assert response.status_code == 200
    assert "FinAlly" in response.text
