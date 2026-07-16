from fastapi import Request

from app.config import settings
from app.core.exceptions import RateLimitError
from app.services.rate_limiter import RateLimiter


async def rate_limit_dependency(request: Request) -> None:
    """
    Проверка rate limit для входящего запроса.

    Args:
        request: Входящий HTTP-запрос.

    Raises:
        RateLimitError: Если лимит запросов превышен.
    """
    client_ip = request.client.host if request.client else "unknown"
    limiter = RateLimiter(
        max_requests=settings.rate_limit_max_requests,
        window_seconds=settings.rate_limit_window_seconds,
        storage_dir=settings.rate_limit_path,
    )
    if not limiter.check(client_ip):
        raise RateLimitError()