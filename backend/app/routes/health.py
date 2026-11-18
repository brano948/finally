"""Health check."""

from fastapi import APIRouter

router = APIRouter(prefix="/api")


@router.get("/health")
async def health() -> dict:
    """Liveness probe for Podman/deployment."""
    return {"status": "ok"}
