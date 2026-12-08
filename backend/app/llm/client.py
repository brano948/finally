"""Real LLM path: environment check, SDK client and the structured-output strategies."""

import logging
import os

from anthropic import (
    APIError,
    AsyncAnthropic,
    AuthenticationError,
    BadRequestError,
    NotFoundError,
    PermissionDeniedError,
    UnprocessableEntityError,
)
from pydantic import ValidationError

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
TOOL = "respond"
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


async def forced_tool(client, model, system, messages) -> LlmReply:
    """Force one tool call whose input schema is the reply schema."""
    response = await client.messages.create(
        model=model,
        max_tokens=MAX_TOKENS,
        system=system,
        messages=messages,
        tools=[
            {
                "name": TOOL,
                "description": "Send the reply to the user",
                "input_schema": LlmReply.model_json_schema(),
            }
        ],
        tool_choice={"type": "tool", "name": TOOL},
    )
    block = next((b for b in response.content if b.type == "tool_use"), None)
    if block is None:
        raise ValueError("no tool_use block in reply")
    return LlmReply.model_validate(block.input)


def first_text(response) -> str:
    """The first text block of a response, or an empty string."""
    block = next((b for b in response.content if b.type == "text"), None)
    return block.text if block else ""


async def json_text(client, model, system, messages) -> LlmReply:
    """Ask for bare JSON; on a parse failure retry once with a correction, then give up."""
    system = f"{system}\nRespond with a single JSON object and nothing else."
    thread = list(messages)
    for _ in range(2):
        response = await client.messages.create(
            model=model, max_tokens=MAX_TOKENS, system=system, messages=thread
        )
        raw = first_text(response)
        try:
            return LlmReply.model_validate_json(raw)
        except ValidationError:
            thread += [
                {"role": "assistant", "content": raw or "(empty)"},
                {
                    "role": "user",
                    "content": "That was not valid JSON for the schema. Reply with only JSON.",
                },
            ]
    raise ValueError("no valid JSON reply after one retry")


ADVANCE = (BadRequestError, NotFoundError, UnprocessableEntityError, ValueError)
STRATEGIES = (native, forced_tool, json_text)


async def ask(system: str, messages: list[dict]) -> LlmReply:
    """Try each strategy in order; every failure ends as chat_unavailable with a fixed detail."""
    model = os.environ["ANTHROPIC_MODEL"]
    async with make_client() as client:
        for strategy in STRATEGIES:
            try:
                reply = await strategy(client, model, system, messages)
            except (AuthenticationError, PermissionDeniedError) as exc:
                logger.warning("LLM auth failed: status %s", exc.status_code)
                raise AppError("chat_unavailable", "AI gateway rejected the token") from None
            except ADVANCE as exc:
                logger.info("LLM strategy %s failed: %s", strategy.__name__, type(exc).__name__)
                continue
            except APIError as exc:
                logger.warning("LLM gateway error: %s", type(exc).__name__)
                raise AppError("chat_unavailable", "AI service unavailable, try again") from None
            logger.info("LLM reply via strategy %s", strategy.__name__)
            return reply
    raise AppError("chat_unavailable", "the AI model did not return a usable reply")
