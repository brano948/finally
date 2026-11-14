"""Service-layer error carrying the API error contract."""


class ApiError(Exception):
    """Error rendered as {"error": code, "detail": detail} with HTTP status."""

    def __init__(self, code: str, detail: str, status: int = 400) -> None:
        super().__init__(detail)
        self.code = code
        self.detail = detail
        self.status = status
