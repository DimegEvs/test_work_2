import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import MetricsModel, RequestLogModel
from app.services.base_service import BaseService

logger = logging.getLogger(__name__)


class MetricsService(BaseService[MetricsModel]):
    """
    Сервис работы с таблицей metrics.
    """

    model = MetricsModel

    @classmethod
    async def increment_counter(
        cls, session: AsyncSession, key: str, amount: int = 1, *, commit: bool = True
    ) -> None:
        stmt = (
            pg_insert(cls.model)
            .values(key=key, value=amount)
            .on_conflict_do_update(
                index_elements=[cls.model.key],
                set_={"value": cls.model.value + amount},
            )
        )
        await session.execute(stmt)
        await session.flush()
        if commit:
            await session.commit()

    @classmethod
    async def get_all_counters(cls, session: AsyncSession) -> dict[str, int]:
        """
        Получение всех счётчиков из таблицы metrics одним запросом.

        Args:
            session: Асинхронная сессия БД.

        Returns:
            Словарь {ключ: значение}.
        """
        result = await session.execute(
            select(cls.model.key, cls.model.value)
        )
        return {row[0]: row[1] for row in result.all()}

    @staticmethod
    async def get_log_stats(session: AsyncSession) -> tuple[int, datetime | None]:
        """
        Получение статистики логов: количество за 24 часа и время последней записи.

        Args:
            session: Асинхронная сессия БД.

        Returns:
            Кортеж (count_24h, last_log_time).
        """
        cutoff = datetime.now(timezone.utc) - timedelta(hours=24)

        count_result = await session.execute(
            select(func.count(RequestLogModel.id)).where(
                RequestLogModel.created_at >= cutoff
            )
        )
        count_24h = count_result.scalar() or 0

        last_result = await session.execute(
            select(RequestLogModel.created_at)
            .order_by(RequestLogModel.created_at.desc())
            .limit(1)
        )
        last_log_time = last_result.scalar_one_or_none()

        return count_24h, last_log_time
