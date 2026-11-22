"""Static frontend serving and the index fallback (UI-01)."""

from fastapi.testclient import TestClient

from app.main import create_app


def static_client(tmp_path, monkeypatch):
    """Build the app over a static tree holding index.html; returns an unentered TestClient."""
    static = tmp_path / "static"
    static.mkdir()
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
