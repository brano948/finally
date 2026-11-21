"""Gateway configuration check for the real LLM path."""

import os

from app.errors import AppError

REQUIRED = ("ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL", "ANTHROPIC_MODEL")


def check_configured() -> None:
    """Raise chat_unavailable naming every missing ANTHROPIC variable; never echoes values."""
    missing = [name for name in REQUIRED if not os.environ.get(name)]
    if missing:
        raise AppError(
            "chat_unavailable", f"AI chat is not configured: missing {', '.join(missing)}"
        )
