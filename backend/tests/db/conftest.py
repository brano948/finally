"""Fixtures giving each test a fresh, initialised SQLite file."""

import pytest

from db import init_db


@pytest.fixture
def db_file(tmp_path, monkeypatch):
    """Point DB_PATH at a temp file and initialise it."""
    path = tmp_path / "test.db"
    monkeypatch.setenv("DB_PATH", str(path))
    init_db()
    return path
