import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import RequestLogModel
from app.services.base_service import BaseService

logger = logging.getLogger(__name__)


class LogService(BaseService[RequestLogModel]):
    """
    Сервис работы с таблицей request_logs.
    """

    model = RequestLogModel

    @classmethod
    async def save_log(
        cls,
        session: AsyncSession,
        *,
        client_ip: str,
        method: str,
        path: str,
        status_code: int,
        processing_time_ms: int | None = None,
        ai_sentiment: str | None = None,
        ai_available: bool = True,
        email_sent: bool = False,
        commit: bool = True,
    ) -> RequestLogModel:
        """
        Создание записи лога запроса.

        Args:
            session: Асинхронная сессия БД.
            client_ip: IP-адрес клиента.
            method: HTTP-метод.
            path: Путь запроса.
            status_code: HTTP-статус.
            processing_time_ms: Время обработки в миллисекундах.
            ai_sentiment: Результат анализа тональности.
            ai_available: Был ли доступен AI.
            email_sent: Было ли отправлено email.
            commit: True — полная фиксация, False — только flush.

        Returns:
            Созданный экземпляр RequestLogModel.
        """
        return await cls.create(
            session,
            commit=commit,
            client_ip=client_ip,
            method=method,
            path=path,
            status_code=status_code,
            processing_time_ms=processing_time_ms,
            ai_sentiment=ai_sentiment,
            ai_available=ai_available,
            email_sent=email_sent,
        )

    @staticmethod
    async def get_recent_logs(
        session: AsyncSession, limit: int = 100, offset: int = 0
    ) -> list[RequestLogModel]:
        """
        Получение последних записей лога с пагинацией.

        Args:
            session: Асинхронная сессия БД.
            limit: Максимальное количество записей.
            offset: Смещение для пагинации.

        Returns:
            Список экземпляров модели.
        """
        stmt = (
            select(RequestLogModel)
            .order_by(RequestLogModel.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await session.execute(stmt)
        return list(result.scalars().all())
