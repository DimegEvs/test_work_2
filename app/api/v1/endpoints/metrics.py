from fastapi import APIRouter

from app.repositories.metrics_repository import MetricsRepository
from app.schemas.metrics import MetricsResponse

router = APIRouter(tags=["metrics"])


@router.get("/metrics", response_model=MetricsResponse)
async def get_metrics() -> MetricsResponse:
    """
    Получение статистики обращений.

    Returns:
        Объект с метриками по запросам, статусам и тональности.
    """
    repo = MetricsRepository()
    data = repo.get_metrics()
    return MetricsResponse(**data)