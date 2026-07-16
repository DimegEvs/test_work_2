class AppException(Exception):
    status_code: int = 500
    detail: str = "Internal server error"

    def __init__(self, detail: str | None = None) -> None:
        if detail:
            self.detail = detail
        super().__init__(self.detail)


class RateLimitError(AppException):
    status_code: int = 429
    detail: str = "Too many requests. Please try again later."


class ValidationError(AppException):
    status_code: int = 422
    detail: str = "Validation error"


class EmailError(AppException):
    status_code: int = 500
    detail: str = "Failed to send email notification"


class AIServiceError(AppException):
    status_code: int = 503
    detail: str = "AI service temporarily unavailable"
