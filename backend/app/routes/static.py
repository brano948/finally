"""Serve the Next.js static export with an index.html fallback."""

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse


def mount_static(app: FastAPI, static_dir: Path) -> None:
    """Serve files from static_dir for non-/api paths; unknown paths get index.html."""
    root = static_dir.resolve()

    @app.get("/{path:path}", include_in_schema=False)
    async def spa(path: str) -> FileResponse:
        if path.startswith("api/") or path == "api":
            raise HTTPException(status_code=404)
        for candidate in (root / path, root / f"{path}.html", root / path / "index.html"):
            resolved = candidate.resolve()
            if resolved.is_file() and resolved.is_relative_to(root):
                return FileResponse(resolved)
        index = root / "index.html"
        if not index.is_file():
            raise HTTPException(status_code=404)
        return FileResponse(index)
