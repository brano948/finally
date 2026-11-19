"""Fixtures for service tests: a temporary database, a bare cache and a frozen source."""

import pytest

from app.db import Database
from app.market import PriceCache


@pytest.fixture
def db(tmp_path):
    database = Database(tmp_path / "t.db")
    database.init()
    yield database
    database.close()


@pytest.fixture
def cache():
    return PriceCache()


@pytest.fixture
def source(cache, make_source):
    return make_source(cache, {})
