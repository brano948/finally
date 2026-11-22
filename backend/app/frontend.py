"""Serve the static frontend export: index fallback for unknown non-API GET and HEAD paths."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.errors import http_error_handler

API_PREFIX = "/api"


def is_api_path(path: str) -> bool:
    """True for the bare API prefix and anything under it."""
    return path == API_PREFIX or path.startswith(API_PREFIX + "/")


def mount_frontend(app: FastAPI, root: Path) -> None:
    """Replace the 404 handler so unknown non-API GET paths get index.html; skip if no index."""
    root = root.resolve()
    index = root / "index.html"
    if not index.is_file():
        return

    async def handler(request, exc: StarletteHTTPException):
        if exc.status_code == 404 and request.method == "GET" and not is_api_path(request.url.path):
            return FileResponse(index)
        return await http_error_handler(request, exc)

    app.add_exception_handler(StarletteHTTPException, handler)
