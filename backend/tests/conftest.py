"""Pytest configuration and fixtures."""

import pytest

from app.market import MarketDataSource


@pytest.fixture(autouse=True)
def no_massive_key(monkeypatch):
    """Clear MASSIVE_API_KEY so a developer .env cannot select the Massive source."""
    monkeypatch.delenv("MASSIVE_API_KEY", raising=False)


LLM_ENV = [
    "ANTHROPIC_AUTH_TOKEN",
    "ANTHROPIC_API_KEY",
    "ANTHROPIC_BASE_URL",
    "ANTHROPIC_MODEL",
    "LLM_MOCK",
]


@pytest.fixture(autouse=True)
def clear_llm_env(monkeypatch):
    """Clear ANTHROPIC_* and LLM_MOCK: app.config loads the developer .env at import."""
    for name in LLM_ENV:
        monkeypatch.delenv(name, raising=False)


class FrozenSource(MarketDataSource):
    """Seeds fixed prices once and never ticks; any ticker is priced on add."""

    def __init__(self, cache, prices: dict):
        self._cache = cache
        self._prices = prices
        self._tickers: list[str] = []

    async def start(self, tickers):
        for ticker in tickers:
            await self.add_ticker(ticker)

    async def stop(self):
        pass

    async def add_ticker(self, ticker):
        if ticker not in self._tickers:
            self._tickers.append(ticker)
        if ticker not in self._cache:
            price = self._prices.get(ticker, 100.0)
            self._cache.update(ticker, price, baseline=price)

    async def remove_ticker(self, ticker):
        if ticker in self._tickers:
            self._tickers.remove(ticker)
        self._cache.remove(ticker)

    def get_tickers(self):
        return list(self._tickers)

    async def validate_ticker(self, ticker):
        await self.add_ticker(ticker)
        return True


@pytest.fixture
def make_source():
    """Factory for a FrozenSource on a given cache."""

    def make(cache, prices: dict | None = None) -> FrozenSource:
        return FrozenSource(cache, prices or {})

    return make
