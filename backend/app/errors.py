"""Error contract: every error body is {"error": "<code>", "detail": "..."}."""

import logging

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)

STATUS = {
    "invalid_ticker": 400,
    "invalid_quantity": 400,
    "invalid_request": 400,
    "insufficient_cash": 400,
    "insufficient_shares": 400,
    "duplicate_watchlist": 400,
    "not_in_watchlist": 400,
    "unknown_ticker": 404,
    "market_unavailable": 502,
    "chat_unavailable": 503,
}


class AppError(Exception):
    """A contract error with a code from STATUS and a human-readable detail."""

    def __init__(self, code: str, detail: str):
        super().__init__(detail)
        self.code = code
        self.detail = detail


async def app_error_handler(request, exc: AppError) -> JSONResponse:
    """Render an AppError with the status mapped from its code."""
    return JSONResponse({"error": exc.code, "detail": exc.detail}, STATUS[exc.code])


async def validation_handler(request, exc: RequestValidationError) -> JSONResponse:
    """Render a malformed request body as 400 invalid_request."""
    return JSONResponse({"error": "invalid_request", "detail": str(exc.errors())}, 400)


async def http_error_handler(request, exc: StarletteHTTPException) -> JSONResponse:
    """Give framework 404 and 405 responses the contract body."""
    code = {404: "not_found", 405: "method_not_allowed"}.get(exc.status_code, "http_error")
    return JSONResponse({"error": code, "detail": exc.detail}, exc.status_code)


async def unexpected_error_handler(request, exc: Exception) -> JSONResponse:
    """Log an unexpected failure and render the contract body without internals."""
    logger.exception("unhandled error", exc_info=exc)
    return JSONResponse({"error": "internal_error", "detail": "unexpected server error"}, 500)


def register_handlers(app: FastAPI) -> None:
    """Install the four exception handlers on the app."""
    app.add_exception_handler(AppError, app_error_handler)
    app.add_exception_handler(RequestValidationError, validation_handler)
    app.add_exception_handler(StarletteHTTPException, http_error_handler)
    app.add_exception_handler(Exception, unexpected_error_handler)
