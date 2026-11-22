"""Real LLM path: environment check, SDK client and the structured-output strategies."""

import logging
import os

from anthropic import APIError, AsyncAnthropic, AuthenticationError, PermissionDeniedError

from app.errors import AppError
from app.llm.schema import LlmReply

REQUIRED = ("ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL", "ANTHROPIC_MODEL")


def check_configured() -> None:
    """Raise chat_unavailable naming every missing ANTHROPIC variable; never echoes values."""
    missing = [name for name in REQUIRED if not os.environ.get(name)]
    if missing:
        raise AppError(
            "chat_unavailable", f"AI chat is not configured: missing {', '.join(missing)}"
        )


MAX_TOKENS = 2048
TIMEOUT_SECONDS = 30.0
logger = logging.getLogger(__name__)


def make_client() -> AsyncAnthropic:
    """One client per request; credentials are passed explicitly so ANTHROPIC_API_KEY cannot win."""
    return AsyncAnthropic(
        auth_token=os.environ["ANTHROPIC_AUTH_TOKEN"],
        base_url=os.environ["ANTHROPIC_BASE_URL"],
        timeout=TIMEOUT_SECONDS,
        max_retries=1,
    )


async def native(client, model, system, messages) -> LlmReply:
    """SDK structured output: the schema goes out as output_config and the SDK validates."""
    response = await client.messages.parse(
        model=model,
        max_tokens=MAX_TOKENS,
        system=system,
        messages=messages,
        output_format=LlmReply,
    )
    if response.parsed_output is None:
        raise ValueError("no structured output in reply")
    return response.parsed_output


async def ask(system: str, messages: list[dict]) -> LlmReply:
    """Ask the gateway for a structured reply; every failure becomes chat_unavailable."""
    model = os.environ["ANTHROPIC_MODEL"]
    async with make_client() as client:
        try:
            reply = await native(client, model, system, messages)
        except (AuthenticationError, PermissionDeniedError) as exc:
            logger.warning("LLM auth failed: status %s", exc.status_code)
            raise AppError("chat_unavailable", "AI gateway rejected the token") from None
        except APIError as exc:
            logger.warning("LLM gateway error: %s", type(exc).__name__)
            raise AppError("chat_unavailable", "AI service unavailable, try again") from None
    logger.info("LLM reply via strategy native")
    return reply
