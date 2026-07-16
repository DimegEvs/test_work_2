import logging
from typing import Generic, TypeVar

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import Base

logger = logging.getLogger(__name__)

ModelT = TypeVar("ModelT", bound=Base)


class BaseService(Generic[ModelT]):
    """
    Базовый generic-сервис для работы с БД.

    Предоставляет универсальные CRUD-методы.
    Все методы — @classmethod, класс не инстанцируется.
    Сессия передаётся первым аргументом вызывающим кодом.
    """

    model: type[ModelT]

    @classmethod
    async def get_by_id(
        cls, session: AsyncSession, id: int
    ) -> ModelT | None:
        """
        Получение записи по ID.

        Args:
            session: Асинхронная сессия БД.
            id: Идентификатор записи.

        Returns:
            Экземпляр модели или None, если не найден.
        """
        return await session.get(cls.model, id)

    @classmethod
    async def list_all(
        cls, session: AsyncSession, limit: int = 100, offset: int = 0
    ) -> list[ModelT]:
        """
        Получение списка записей с пагинацией.

        Args:
            session: Асинхронная сессия БД.
            limit: Максимальное количество записей.
            offset: Смещение для пагинации.

        Returns:
            Список экземпляров модели.
        """
        stmt = select(cls.model).limit(limit).offset(offset)
        result = await session.execute(stmt)
        return list(result.scalars().all())

    @classmethod
    async def create(
        cls, session: AsyncSession, *, commit: bool = True, **kwargs
    ) -> ModelT:
        """
        Создание записи в БД.

        Args:
            session: Асинхронная сессия БД.
            commit: True — flush+commit+refresh, False — только flush.
            **kwargs: Поля и значения для создания.

        Returns:
            Созданный экземпляр модели.
        """
        instance = cls.model(**kwargs)
        session.add(instance)
        await session.flush()
        if commit:
            await session.commit()
            await session.refresh(instance)
        logger.debug(f"Created {cls.model.__name__} id={instance.id}")
        return instance

    @classmethod
    async def update(
        cls, session: AsyncSession, instance: ModelT, *, commit: bool = True, **kwargs
    ) -> ModelT:
        """
        Обновление записи.

        Args:
            session: Асинхронная сессия БД.
            instance: Экземпляр модели для обновления.
            commit: True — flush+commit+refresh, False — только flush.
            **kwargs: Поля и новые значения.

        Returns:
            Обновлённый экземпляр модели.
        """
        for key, value in kwargs.items():
            setattr(instance, key, value)
        await session.flush()
        if commit:
            await session.commit()
            await session.refresh(instance)
        logger.debug(f"Updated {instance.__class__.__name__} id={instance.id}")
        return instance

    @classmethod
    async def delete(
        cls, session: AsyncSession, instance: ModelT, *, commit: bool = True
    ) -> None:
        """
        Удаление записи.

        Args:
            session: Асинхронная сессия БД.
            instance: Экземпляр модели для удаления.
            commit: True — flush+commit, False — только flush.
        """
        await session.delete(instance)
        await session.flush()
        if commit:
            await session.commit()
        logger.debug(f"Deleted {instance.__class__.__name__} id={instance.id}")
