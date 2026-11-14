"""Input normalisation at the API boundary."""

import re

from app.services.errors import ApiError

TICKER_RE = re.compile(r"^[A-Z.\-]{1,5}$")
SIDES = ("buy", "sell")


def normalize_ticker(raw: str) -> str:
    """Uppercase and trim; 1-5 characters from A-Z, '.' and '-'."""
    ticker = str(raw).strip().upper()
    if not TICKER_RE.fullmatch(ticker):
        raise ApiError("invalid_ticker", f"Invalid ticker: {raw!r}")
    return ticker


def normalize_quantity(raw: float) -> float:
    """Round to 4 decimals; must be greater than 0 after rounding."""
    try:
        quantity = round(float(raw), 4)
    except (TypeError, ValueError):
        raise ApiError("invalid_quantity", f"Invalid quantity: {raw!r}") from None
    if not quantity > 0:
        raise ApiError("invalid_quantity", f"Quantity must be greater than 0: {raw!r}")
    return quantity


def normalize_side(raw: str) -> str:
    """Lowercase 'buy' or 'sell'."""
    side = str(raw).strip().lower()
    if side not in SIDES:
        raise ApiError("invalid_side", f"Side must be buy or sell: {raw!r}")
    return side
