"""Exception handlers that render the {"error", "detail"} contract."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.services.errors import ApiError


def register_error_handlers(app: FastAPI) -> None:
    """Map ApiError and request validation failures to the error contract."""

    @app.exception_handler(ApiError)
    async def api_error(_: Request, exc: ApiError) -> JSONResponse:
        return JSONResponse({"error": exc.code, "detail": exc.detail}, status_code=exc.status)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        code = "invalid_quantity" if any("quantity" in e["loc"] for e in exc.errors()) else "invalid_request"
        return JSONResponse({"error": code, "detail": str(exc.errors())}, status_code=400)
