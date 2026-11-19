"""HTTP contract of the watchlist routes."""

from unittest.mock import AsyncMock

from urllib3.exceptions import HTTPError

import app.routes.watchlist as routes
import app.services.watchlist as service
from app.config import DEFAULT_TICKERS


def listed(client) -> list[str]:
    return [e["ticker"] for e in client.get("/api/watchlist").json()]


def test_post_adds_ticker_then_get_lists_it(frozen_client):
    response = frozen_client.post("/api/watchlist", json={"ticker": "PYPL"})
    assert response.status_code == 200
    assert response.json() == {"ticker": "PYPL"}
    entries = frozen_client.get("/api/watchlist").json()
    entry = next(e for e in entries if e["ticker"] == "PYPL")
    assert entry["price"] == 100.0
    assert "PYPL" in frozen_client.app.state.source.get_tickers()


def test_get_lists_ten_defaults_with_price_and_daily_change(frozen_client):
    response = frozen_client.get("/api/watchlist")
    assert response.status_code == 200
    entries = response.json()
    assert [e["ticker"] for e in entries] == DEFAULT_TICKERS
    assert all(e["price"] == 100.0 for e in entries)
    assert all(e["daily_change_percent"] == 0.0 for e in entries)


def test_post_duplicate_returns_400_duplicate_watchlist(frozen_client):
    response = frozen_client.post("/api/watchlist", json={"ticker": "AAPL"})
    assert response.status_code == 400
    assert response.json()["error"] == "duplicate_watchlist"
    assert response.json()["detail"]
    assert len(listed(frozen_client)) == 10


def test_post_malformed_returns_400_invalid_ticker(frozen_client):
    response = frozen_client.post("/api/watchlist", json={"ticker": "AB1"})
    assert response.status_code == 400
    assert response.json()["error"] == "invalid_ticker"


def test_post_unknown_ticker_returns_404_unknown_ticker(frozen_client, monkeypatch):
    source = frozen_client.app.state.source
    monkeypatch.setattr(source, "validate_ticker", AsyncMock(return_value=False))
    response = frozen_client.post("/api/watchlist", json={"ticker": "NOPE"})
    assert response.status_code == 404
    assert response.json()["error"] == "unknown_ticker"
    assert "NOPE" not in source.get_tickers()


def test_post_massive_error_returns_502_without_upstream_text(frozen_client, monkeypatch):
    source = frozen_client.app.state.source
    failure = AsyncMock(side_effect=HTTPError("upstream secret text"))
    monkeypatch.setattr(source, "validate_ticker", failure)
    response = frozen_client.post("/api/watchlist", json={"ticker": "PYPL"})
    assert response.status_code == 502
    assert response.json()["error"] == "market_unavailable"
    assert "upstream secret text" not in response.text


def test_delete_absent_returns_400_not_in_watchlist(frozen_client):
    response = frozen_client.delete("/api/watchlist/PYPL")
    assert response.status_code == 400
    assert response.json()["error"] == "not_in_watchlist"


def test_delete_malformed_returns_400_invalid_ticker(frozen_client):
    response = frozen_client.delete("/api/watchlist/AB1")
    assert response.status_code == 400
    assert response.json()["error"] == "invalid_ticker"


def test_delete_removes_ticker_and_get_omits_it(frozen_client):
    response = frozen_client.delete("/api/watchlist/GOOGL")
    assert response.status_code == 200
    assert response.json() == {"ticker": "GOOGL"}
    assert "GOOGL" not in listed(frozen_client)
    assert "GOOGL" not in frozen_client.app.state.source.get_tickers()


def test_held_ticker_keeps_price_after_delete(frozen_client):
    trade = {"ticker": "AAPL", "quantity": 1, "side": "buy"}
    assert frozen_client.post("/api/portfolio/trade", json=trade).status_code == 200
    assert frozen_client.delete("/api/watchlist/AAPL").status_code == 200
    positions = frozen_client.get("/api/portfolio").json()["positions"]
    held = next(p for p in positions if p["ticker"] == "AAPL")
    assert held["current_price"] == 100.0
    assert "AAPL" in frozen_client.app.state.source.get_tickers()


def test_watchlist_routes_registered(frozen_client):
    pairs = {
        (route.path, method)
        for route in frozen_client.app.routes
        if hasattr(route, "methods")
        for method in route.methods
    }
    assert ("/api/watchlist", "GET") in pairs
    assert ("/api/watchlist", "POST") in pairs
    assert ("/api/watchlist/{ticker}", "DELETE") in pairs


def test_route_calls_shared_service():
    assert routes.add_ticker is service.add_ticker
    assert routes.remove_ticker is service.remove_ticker
