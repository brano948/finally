"""Health check route."""

from fastapi import APIRouter

router = APIRouter(prefix="/api", tags=["system"])


@router.get("/health")
async def health() -> dict[str, str]:
    """Liveness probe for Docker and deployment."""
    return {"status": "ok"}
