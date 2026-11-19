"""API test client running the real app on a temporary database."""

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    with TestClient(create_app()) as c:
        yield c


@pytest.fixture
def frozen_client(tmp_path, monkeypatch, make_source):
    """Real app with a market source that never moves prices (AAPL at 100.0)."""
    monkeypatch.setenv("DB_PATH", str(tmp_path / "frozen.db"))
    monkeypatch.setattr(
        "app.main.create_market_data_source",
        lambda cache: make_source(cache, {"AAPL": 100.0}),
    )
    with TestClient(create_app()) as c:
        yield c
