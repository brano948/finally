"""The stream route as mounted by create_app.

The stream is endless, so the endpoint is called directly with a stand-in
request on the TestClient's event loop; a TestClient get would never return.
"""

import json

from app.config import DEFAULT_TICKERS

STREAM_PATH = "/api/stream/prices"
ENTRY_KEYS = {"price", "previous_price", "timestamp", "direction", "daily_change_percent"}


class FakeRequest:
    """Stand-in request that reports connected for N checks, then disconnected."""

    def __init__(self, connected_checks: int = 0):
        self._remaining = connected_checks
        self.client = None

    async def is_disconnected(self) -> bool:
        if self._remaining <= 0:
            return True
        self._remaining -= 1
        return False


def stream_route(app):
    return next(r for r in app.routes if r.path == STREAM_PATH)


async def call_endpoint(app, connected_checks: int):
    """Call the mounted endpoint and return the response."""
    return await stream_route(app).endpoint(FakeRequest(connected_checks))


async def read_chunks(app, connected_checks: int) -> list[str]:
    """Return every chunk the mounted stream yields before the client disconnects."""
    response = await call_endpoint(app, connected_checks)
    return [chunk async for chunk in response.body_iterator]


def test_stream_route_mounted_with_sse_headers(frozen_client):
    """The route is a GET on the stream path and answers with SSE headers."""
    app = frozen_client.app
    assert "GET" in stream_route(app).methods
    response = frozen_client.portal.call(call_endpoint, app, 0)
    frozen_client.portal.call(response.body_iterator.aclose)
    assert response.media_type == "text/event-stream"
    assert response.headers["cache-control"] == "no-cache"
    assert response.headers["x-accel-buffering"] == "no"


def test_first_event_batches_default_tickers_with_required_keys(frozen_client):
    """The first data event after the retry line holds the ten defaults with all keys."""
    chunks = frozen_client.portal.call(read_chunks, frozen_client.app, 1)
    assert chunks[0].startswith("retry:")
    body = json.loads(chunks[1].removeprefix("data: "))
    assert set(body["prices"]) == set(DEFAULT_TICKERS)
    assert all(set(entry) >= ENTRY_KEYS for entry in body["prices"].values())
    assert body["market_closed"] is False


def read_event(client) -> dict:
    """The first data event the mounted stream sends in the current state."""
    chunks = client.portal.call(read_chunks, client.app, 1)
    return json.loads(chunks[1].removeprefix("data: "))


def buy(client, ticker: str) -> None:
    response = client.post(
        "/api/portfolio/trade", json={"ticker": ticker, "quantity": 1, "side": "buy"}
    )
    assert response.status_code == 200


def test_stream_follows_tracked_set(frozen_client):
    """Traded and held tickers stay in the stream; an unheld removed ticker leaves."""
    assert set(read_event(frozen_client)["prices"]) == set(DEFAULT_TICKERS)

    buy(frozen_client, "PYPL")
    assert "PYPL" in read_event(frozen_client)["prices"]

    buy(frozen_client, "AAPL")
    assert frozen_client.delete("/api/watchlist/AAPL").status_code == 200
    assert "AAPL" in read_event(frozen_client)["prices"]

    assert frozen_client.delete("/api/watchlist/GOOGL").status_code == 200
    body = read_event(frozen_client)
    assert "GOOGL" not in body["prices"]
    assert {"AAPL", "PYPL"} <= set(body["prices"])
    assert body["market_closed"] is False
