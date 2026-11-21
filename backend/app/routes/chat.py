"""Chat routes."""

from typing import Annotated

from fastapi import APIRouter, Request
from pydantic import BaseModel, StringConstraints

from app.services.chat import handle, list_history

router = APIRouter(prefix="/api/chat")


class ChatRequest(BaseModel):
    """Body of POST /api/chat: a trimmed message of 1 to 2000 characters."""

    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


@router.get("")
def get_chat(request: Request) -> list[dict]:
    """Stored conversation, oldest first."""
    return list_history(request.app.state.db)


@router.post("")
async def post_chat(body: ChatRequest, request: Request) -> dict:
    """Run one chat turn; the service holds the chat lock."""
    state = request.app.state
    return await handle(state.db, state.cache, state.source, body.message, state.chat_lock)
