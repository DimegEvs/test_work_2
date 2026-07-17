import asyncio
from collections.abc import AsyncGenerator
from unittest.mock import AsyncMock, patch

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.config import settings
from app.db.base import Base
from app.db.database import get_db
from app.main import app

TEST_DATABASE_URL = settings.test_database_url

test_engine = create_async_engine(TEST_DATABASE_URL, echo=False, poolclass=NullPool)
test_session_factory = async_sessionmaker(
    test_engine, class_=AsyncSession, expire_on_commit=False
)


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="session", autouse=True)
async def create_tables():
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await test_engine.dispose()


async def _clean_tables(session: AsyncSession) -> None:
    for table in ["contact_requests", "request_logs", "metrics"]:
        await session.execute(text(f"TRUNCATE TABLE {table} RESTART IDENTITY CASCADE"))
    await session.commit()


@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    async with test_session_factory() as session:
        await _clean_tables(session)
        yield session
        await _clean_tables(session)


async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
    async with test_session_factory() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise


async def _override_rate_limit() -> None:
    return None


def _mock_ai():
    mock = AsyncMock()
    mock.analyze_sentiment = AsyncMock(return_value=("neutral", True))
    mock.generate_reply = AsyncMock(return_value=("Тестовый ответ", True))
    mock.available = True
    mock.check = AsyncMock(return_value=True)
    return patch("app.handlers.contact_handler.AIClient", return_value=mock)


def _mock_email():
    mock = AsyncMock()
    mock.send_owner_email = AsyncMock(return_value=True)
    mock.send_user_copy = AsyncMock(return_value=True)
    return patch("app.handlers.contact_handler.EmailClient", return_value=mock)


def _mock_smtp():
    mock = AsyncMock()
    mock.starttls = AsyncMock()
    mock.login = AsyncMock()
    return patch("aiosmtplib.SMTP", return_value=mock)


@pytest_asyncio.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    from app.api.deps import rate_limit_dependency

    async with test_session_factory() as cleanup_session:
        await _clean_tables(cleanup_session)

    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[rate_limit_dependency] = _override_rate_limit

    with _mock_ai(), _mock_email(), _mock_smtp():
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            yield ac

    app.dependency_overrides.clear()
    async with test_session_factory() as cleanup_session:
        await _clean_tables(cleanup_session)
