import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.metrics import MetricsResponse
from app.services import MetricsService

logger = logging.getLogger(__name__)


class MetricsHandler:
    """
    Обработчик бизнес-логики метрик.

    Агрегирует данные из БД и формирует ответ.
    """

    async def get_metrics(self, session: AsyncSession) -> MetricsResponse:
        """
        Получение сводной статистики обращений.

        Args:
            session: Асинхронная сессия БД.

        Returns:
            Объект с метриками по запросам, статусам и тональности.
        """
        counters = await MetricsService.get_all_counters(session)
        last_24h, last_log = await MetricsService.get_log_stats(session)

        by_status = {
            k.split(":")[1]: v for k, v in counters.items() if k.startswith("status:")
        }
        by_sentiment = {
            k.split(":")[1]: v for k, v in counters.items() if k.startswith("sentiment:")
        }

        return MetricsResponse(
            total_requests=counters.get("total_requests", 0),
            by_status=by_status,
            by_sentiment=by_sentiment,
            last_24h_count=last_24h,
            last_request_at=last_log.isoformat() if last_log else None,
            ai_available_count=counters.get("ai_available", 0),
            ai_fallback_count=counters.get("ai_fallback", 0),
        )
