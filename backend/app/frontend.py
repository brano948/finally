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

    def page_for(path: str) -> Path:
        """The static file the path names when it lies inside root, else the index.

        A path with a NUL character never names a file and would crash resolve(); an
        over-long segment raises OSError (ENAMETOOLONG on Linux). Both fall back to the index.
        """
        if "\x00" in path:
            return index
        try:
            candidate = (root / path.lstrip("/")).resolve()
            if candidate.is_relative_to(root) and candidate.is_file():
                return candidate
        except OSError:
            pass
        return index

    async def handler(request, exc: StarletteHTTPException):
        path = request.url.path
        if exc.status_code == 404 and request.method in ("GET", "HEAD") and not is_api_path(path):
            return FileResponse(page_for(path))
        return await http_error_handler(request, exc)

    app.add_exception_handler(StarletteHTTPException, handler)
