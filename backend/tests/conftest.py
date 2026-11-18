"""Pytest configuration and fixtures."""

import pytest


@pytest.fixture(autouse=True)
def no_massive_key(monkeypatch):
    """Clear MASSIVE_API_KEY so a developer .env cannot select the Massive source."""
    monkeypatch.delenv("MASSIVE_API_KEY", raising=False)
