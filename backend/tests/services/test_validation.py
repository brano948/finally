"""Tests for API boundary normalisation."""

import pytest

from app.services.errors import ApiError
from app.services.validation import normalize_quantity, normalize_side, normalize_ticker


@pytest.mark.parametrize("raw,expected", [(" aapl ", "AAPL"), ("brk.b", "BRK.B"), ("A", "A"), ("bf-b", "BF-B")])
def test_ticker_normalised(raw, expected):
    assert normalize_ticker(raw) == expected


@pytest.mark.parametrize("raw", ["", "  ", "TOOLONG", "AB1", "A B", "$X"])
def test_ticker_invalid(raw):
    with pytest.raises(ApiError) as exc:
        normalize_ticker(raw)
    assert exc.value.code == "invalid_ticker"
    assert exc.value.status == 400


def test_quantity_rounded_to_4_decimals():
    assert normalize_quantity(1.123456) == 1.1235


@pytest.mark.parametrize("raw", [0, -1, 0.00001, "abc", None, float("nan")])
def test_quantity_invalid(raw):
    with pytest.raises(ApiError) as exc:
        normalize_quantity(raw)
    assert exc.value.code == "invalid_quantity"


def test_side():
    assert normalize_side(" BUY ") == "buy"
    with pytest.raises(ApiError):
        normalize_side("short")
