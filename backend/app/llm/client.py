"""Anthropic client and structured-output call, configured only from the environment.

Native structured output (messages.parse / output_config.format) was verified to fail on
the configured gateway: it ignores the schema and returns fenced JSON text. The forced tool
call works, so it is the first path; JSON text with one retry is the fallback.
"""

import json
import logging
import os
from pathlib import Path

from anthropic import AsyncAnthropic
from dotenv import load_dotenv
from pydantic import ValidationError

from app.llm.schemas import LLMReply

ENV_FILE = Path(__file__).resolve().parents[3] / ".env"
log = logging.getLogger(__name__)
MAX_TOKENS = 2048
REQUIRED_VARS = ("ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL", "ANTHROPIC_MODEL")


class LLMConfigError(RuntimeError):
    """Raised when the ANTHROPIC_* configuration is missing."""


class LLMReplyError(RuntimeError):
    """Raised when the model reply cannot be read as the expected JSON."""


def load_config() -> str:
    """Load .env for local runs, check required variables, return the model name."""
    load_dotenv(ENV_FILE)
    missing = [name for name in REQUIRED_VARS if not os.environ.get(name)]
    if missing:
        raise LLMConfigError(f"LLM is not configured: missing {', '.join(missing)}")
    return os.environ["ANTHROPIC_MODEL"]


def _text(response) -> str:
    return "".join(b.text for b in response.content if b.type == "text")


def _parse_json(text: str) -> LLMReply:
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise LLMReplyError("no JSON object in reply")
    try:
        return LLMReply.model_validate(json.loads(text[start : end + 1]))
    except (ValueError, ValidationError) as exc:
        raise LLMReplyError(str(exc)) from exc


async def _forced_tool(client, model, system, messages) -> LLMReply:
    tool = {
        "name": "respond",
        "description": "Send the reply to the user with any trades and watchlist changes.",
        "input_schema": LLMReply.model_json_schema(),
    }
    response = await client.messages.create(
        model=model, max_tokens=MAX_TOKENS, system=system, messages=messages,
        tools=[tool], tool_choice={"type": "tool", "name": "respond"},
    )
    block = next((b for b in response.content if b.type == "tool_use"), None)
    if block is None:
        raise LLMReplyError("no tool call in reply")
    return LLMReply.model_validate(block.input)


async def _json_text(client, model, system, messages) -> LLMReply:
    for _ in range(2):
        response = await client.messages.create(
            model=model, max_tokens=MAX_TOKENS, system=system, messages=messages
        )
        try:
            return _parse_json(_text(response))
        except LLMReplyError:
            continue
    raise LLMReplyError("reply was not valid JSON after one retry")


async def ask(system: str, messages: list[dict]) -> LLMReply:
    """Call the LLM: forced tool call, then JSON text with one retry.

    Native structured output was verified to be ignored by the configured gateway.
    """
    model = load_config()
    client = AsyncAnthropic()
    paths = (_forced_tool, _json_text)
    for path in paths[:-1]:
        try:
            return await path(client, model, system, messages)
        except Exception as exc:
            log.warning("LLM path %s failed: %s", path.__name__, type(exc).__name__)
    return await paths[-1](client, model, system, messages)
