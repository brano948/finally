"""Chat routes; the logic lives in app.llm."""

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.llm import LLMConfigError, handle_chat
from db import queries as q

router = APIRouter(prefix="/api/chat", tags=["chat"])


class ChatRequest(BaseModel):
    """Body for POST /api/chat."""

    message: str


@router.post("")
async def chat(body: ChatRequest, request: Request):
    """Send a message; returns {message, actions}."""
    state = request.app.state
    try:
        return await handle_chat(body.message, state.cache, state.source)
    except LLMConfigError as exc:
        return JSONResponse({"error": "llm_not_configured", "detail": str(exc)}, status_code=503)


@router.get("")
async def history() -> list[dict]:
    """Stored conversation history."""
    return q.list_chat(limit=1000)
