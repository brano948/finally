"""Ticker and quantity normalisation rules."""

import math

import pytest

from app.errors import AppError
from app.services.tickers import normalize_quantity, normalize_ticker


def test_ticker_normalisation():
    """Padded lowercase is upper-cased; 1 and 5 letters pass; bad shapes and non-ASCII fail."""
    assert normalize_ticker(" aapl ") == "AAPL"
    assert normalize_ticker("A") == "A"
    assert normalize_ticker("ABCDE") == "ABCDE"
    for raw in ["ABCDEF", "AB1", "", "   ", "A B", "$AAPL", "ß"]:
        with pytest.raises(AppError) as exc:
            normalize_ticker(raw)
        assert exc.value.code == "invalid_ticker"


def test_quantity_rules():
    """Quantities round to 4 dp; zero, negatives, sub-precision and non-finite values fail."""
    assert normalize_quantity(1.23456) == 1.2346
    assert normalize_quantity(0.0001) == 0.0001
    for raw in [0, -1, 0.00001, math.nan, math.inf, -math.inf]:
        with pytest.raises(AppError) as exc:
            normalize_quantity(raw)
        assert exc.value.code == "invalid_quantity"
