"""Error contract: every error body has error and detail keys (API-01, API-02)."""

import pytest

from app.errors import STATUS


def post_raw(client, body: dict):
    return client.post("/api/portfolio/trade", json=body)


def test_unknown_path_404_contract(frozen_client):
    response = frozen_client.get("/api/nope")
    assert response.status_code == 404
    body = response.json()
    assert body["error"] == "not_found"
    assert "detail" in body


def test_wrong_method_405_contract(frozen_client):
    response = frozen_client.get("/api/portfolio/trade")
    assert response.status_code == 405
    body = response.json()
    assert body["error"] == "method_not_allowed"
    assert "detail" in body


def test_missing_field_400_invalid_request(frozen_client):
    response = post_raw(frozen_client, {"ticker": "AAPL", "side": "buy"})
    assert response.status_code == 400
    body = response.json()
    assert body["error"] == "invalid_request"
    assert "detail" in body


def test_empty_post_body_400(frozen_client):
    response = frozen_client.post("/api/portfolio/trade")
    assert response.status_code == 400
    assert response.json()["error"] == "invalid_request"


def test_non_ascii_ticker_gives_json_400(frozen_client):
    response = post_raw(frozen_client, {"ticker": "ßß", "quantity": 1, "side": "buy"})
    assert response.status_code == 400
    assert response.json()["error"] == "invalid_ticker"


def test_side_invalid_400(frozen_client):
    response = post_raw(frozen_client, {"ticker": "AAPL", "quantity": 1, "side": "hold"})
    assert response.status_code == 400
    assert response.json()["error"] == "invalid_request"


@pytest.mark.parametrize(
    ("code", "status"),
    [
        ("invalid_ticker", 400),
        ("invalid_quantity", 400),
        ("insufficient_cash", 400),
        ("unknown_ticker", 404),
        ("market_unavailable", 502),
        ("chat_unavailable", 503),
    ],
)
def test_status_map_values(code, status):
    assert STATUS[code] == status
