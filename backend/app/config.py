"""Environment-driven settings. Local runs read .env from the project root."""

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

DEFAULT_USER = "default"
DEFAULT_TICKERS = ["AAPL", "GOOGL", "MSFT", "AMZN", "TSLA", "NVDA", "META", "JPM", "V", "NFLX"]
STARTING_CASH = 10000.0


def db_path() -> Path:
    """SQLite file location: DB_PATH env var, else <root>/db/finally.db."""
    return Path(os.environ.get("DB_PATH", ROOT / "db" / "finally.db"))


def static_dir() -> Path:
    """Static frontend export: STATIC_DIR env var, else <root>/frontend/out; read at call time."""
    return Path(os.environ.get("STATIC_DIR", ROOT / "frontend" / "out"))


def llm_mock() -> bool:
    """True when LLM_MOCK is the word true (any case); read at call time."""
    return os.environ.get("LLM_MOCK", "").lower() == "true"
