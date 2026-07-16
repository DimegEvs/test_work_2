from datetime import datetime, timezone

from fastapi import APIRouter

from app.config import settings
from app.schemas.health import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def get_health() -> HealthResponse:
    """
    Проверка статуса сервиса.

    Returns:
        Объект с информацией о состоянии приложения.
    """
    return HealthResponse(
        status="ok",
        version=settings.app_version,
        ai_available=settings.openai_configured,
        smtp_enabled=settings.smtp_enabled,
        timestamp=datetime.now(timezone.utc).isoformat(),
    )