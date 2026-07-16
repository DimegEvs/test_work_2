import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import ContactRequestModel
from app.services.base_service import BaseService

logger = logging.getLogger(__name__)


class ContactService(BaseService[ContactRequestModel]):
    """
    Сервис работы с таблицей contact_requests.
    """

    model = ContactRequestModel

    @classmethod
    async def create_contact(
        cls,
        session: AsyncSession,
        *,
        name: str,
        phone: str,
        email: str,
        comment: str,
        sentiment: str | None = None,
        ai_reply: str | None = None,
        client_ip: str = "",
        warnings: str | None = None,
        commit: bool = True,
    ) -> ContactRequestModel:
        """
        Создание записи обращения в БД.

        Args:
            session: Асинхронная сессия БД.
            name: Имя пользователя.
            phone: Телефон пользователя.
            email: Email пользователя.
            comment: Текст комментария.
            sentiment: Результат анализа тональности.
            ai_reply: Сгенерированный AI-ответ.
            client_ip: IP-адрес клиента.
            warnings: Строка с предупреждениями.
            commit: True — полная фиксация, False — только flush.

        Returns:
            Созданный экземпляр ContactRequestModel.
        """
        return await cls.create(
            session,
            commit=commit,
            name=name,
            phone=phone,
            email=email,
            comment=comment,
            sentiment=sentiment,
            ai_reply=ai_reply,
            client_ip=client_ip,
            warnings=warnings,
        )

    @classmethod
    async def get_by_email(
        cls, session: AsyncSession, email: str
    ) -> ContactRequestModel | None:
        """
        Поиск обращения по email.

        Args:
            session: Асинхронная сессия БД.
            email: Email для поиска.

        Returns:
            Экземпляр модели или None.
        """
        stmt = select(cls.model).where(cls.model.email == email).limit(1)
        result = await session.execute(stmt)
        return result.scalar_one_or_none()
