"""Unhandled exceptions return the error contract without leaking internals (WR-02)."""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.errors import register_handlers


def make_app() -> FastAPI:
    app = FastAPI()
    register_handlers(app)

    @app.get("/boom")
    async def boom():
        raise RuntimeError("secret internal detail")

    return app


def test_unhandled_error_returns_contract_500(caplog):
    client = TestClient(make_app(), raise_server_exceptions=False)
    with caplog.at_level("ERROR"):
        response = client.get("/boom")
    assert response.status_code == 500
    assert response.json() == {"error": "internal_error", "detail": "unexpected server error"}
    assert "secret internal detail" not in response.text
    assert any(
        r.exc_info and r.exc_info[0] is RuntimeError for r in caplog.records
    )
