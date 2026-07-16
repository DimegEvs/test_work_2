from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.handlers.metrics_handler import MetricsHandler
from app.schemas.metrics import MetricsResponse

router = APIRouter(tags=["metrics"])


@router.get("/metrics", response_model=MetricsResponse)
async def get_metrics(session: AsyncSession = Depends(get_db)) -> MetricsResponse:
    """
    Получение статистики обращений.

    Args:
        session: Асинхронная сессия БД.

    Returns:
        Объект с метриками по запросам, статусам и тональности.
    """
    handler = MetricsHandler()
    return await handler.get_metrics(session)