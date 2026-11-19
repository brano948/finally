"""Normalisation of tickers and quantities at the API boundary."""

import math
import re

from app.errors import AppError

TICKER_RE = re.compile(r"[A-Za-z.\-]{1,5}")


def normalize_ticker(raw: str) -> str:
    """Trim, validate as 1-5 ASCII characters from A-Z . -, and upper-case."""
    stripped = (raw or "").strip()
    if not TICKER_RE.fullmatch(stripped):
        raise AppError("invalid_ticker", f"'{raw}' is not a valid ticker")
    return stripped.upper()


def normalize_quantity(raw: float) -> float:
    """Round to 4 decimals and require a finite value greater than zero."""
    try:
        quantity = round(float(raw), 4)
    except (TypeError, ValueError):
        raise AppError("invalid_quantity", f"'{raw}' is not a number") from None
    if not math.isfinite(quantity) or quantity <= 0:
        raise AppError("invalid_quantity", "quantity must be a finite number greater than 0")
    return quantity
