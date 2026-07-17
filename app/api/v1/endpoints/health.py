import logging
from datetime import datetime, timezone

import aiosmtplib
from fastapi import APIRouter

from app.config import settings
from app.integrations.ai_client import AIClient
from app.schemas.health import HealthResponse

logger = logging.getLogger(__name__)

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def get_health() -> HealthResponse:
    smtp_available = False
    if settings.smtp_enabled:
        try:
            async with aiosmtplib.SMTP(
                hostname=settings.smtp_host,
                port=settings.smtp_port,
                use_tls=settings.smtp_use_tls,
            ) as smtp:
                await smtp.starttls()
                await smtp.login(settings.smtp_username, settings.smtp_password)
                smtp_available = True
        except Exception:
            logger.warning("SMTP connection check failed")

    ai_available = False
    if settings.openai_configured:
        ai = AIClient()
        ai_available = await ai.check()
    else:
        logger.warning("AI not configured")

    return HealthResponse(
        status="ok",
        version=settings.app_version,
        ai_available=ai_available,
        smtp_enabled=smtp_available,
        timestamp=datetime.now(timezone.utc).isoformat(),
    )