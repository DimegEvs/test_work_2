import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.services import ContactService, LogService, MetricsService


@pytest.mark.asyncio
async def test_contact_service_create(db_session: AsyncSession):
    contact = await ContactService.create_contact(
        db_session,
        name="Тест Тестов",
        phone="+79991234567",
        email="test@example.com",
        comment="Тестовое сообщение для проверки.",
        sentiment="positive",
        client_ip="127.0.0.1",
    )
    assert contact.id is not None
    assert contact.name == "Тест Тестов"
    assert contact.sentiment == "positive"


@pytest.mark.asyncio
async def test_contact_service_get_by_id(db_session: AsyncSession):
    created = await ContactService.create_contact(
        db_session,
        name="Иван",
        phone="+79991234567",
        email="ivan@example.com",
        comment="Тестовое сообщение.",
        client_ip="127.0.0.1",
    )
    found = await ContactService.get_by_id(db_session, created.id)
    assert found is not None
    assert found.email == "ivan@example.com"


@pytest.mark.asyncio
async def test_contact_service_get_by_email(db_session: AsyncSession):
    await ContactService.create_contact(
        db_session,
        name="Иван",
        phone="+79991234567",
        email="find@example.com",
        comment="Тестовое сообщение.",
        client_ip="127.0.0.1",
    )
    found = await ContactService.get_by_email(db_session, "find@example.com")
    assert found is not None
    assert found.name == "Иван"


@pytest.mark.asyncio
async def test_contact_service_list_all(db_session: AsyncSession):
    for i in range(5):
        await ContactService.create_contact(
            db_session,
            name=f"User {i}",
            phone="+79991234567",
            email=f"user{i}@example.com",
            comment=f"Сообщение номер {i}.",
            client_ip="127.0.0.1",
            commit=False,
        )
    await db_session.commit()

    contacts = await ContactService.list_all(db_session, limit=10)
    assert len(contacts) == 5


@pytest.mark.asyncio
async def test_contact_service_commit_false_rollback(db_session: AsyncSession):
    await ContactService.create_contact(
        db_session,
        name="No Commit",
        phone="+79991234567",
        email="nocommit@example.com",
        comment="Тестовое сообщение.",
        client_ip="127.0.0.1",
        commit=False,
    )
    await db_session.rollback()
    found = await ContactService.get_by_email(db_session, "nocommit@example.com")
    assert found is None


@pytest.mark.asyncio
async def test_log_service_save_and_list(db_session: AsyncSession):
    await LogService.save_log(
        db_session,
        client_ip="127.0.0.1",
        method="POST",
        path="/api/contact",
        status_code=200,
        ai_sentiment="positive",
        ai_available=True,
        email_sent=True,
    )

    logs = await LogService.get_recent_logs(db_session, limit=10)
    assert len(logs) == 1
    assert logs[0].status_code == 200


@pytest.mark.asyncio
async def test_metrics_service_increment_and_get(db_session: AsyncSession):
    await MetricsService.increment_counter(db_session, "total_requests", commit=False)
    await MetricsService.increment_counter(db_session, "total_requests", commit=False)
    await MetricsService.increment_counter(db_session, "status:200", commit=False)
    await db_session.commit()

    counters = await MetricsService.get_all_counters(db_session)
    assert counters["total_requests"] == 2
    assert counters["status:200"] == 1


@pytest.mark.asyncio
async def test_metrics_service_increment_new_key_inserted(db_session: AsyncSession):
    await MetricsService.increment_counter(db_session, "sentiment:positive", commit=False)
    await db_session.commit()

    counters = await MetricsService.get_all_counters(db_session)
    assert "sentiment:positive" in counters
    assert counters["sentiment:positive"] == 1


@pytest.mark.asyncio
async def test_metrics_service_increment_many(db_session: AsyncSession):
    for _ in range(50):
        await MetricsService.increment_counter(db_session, "total_requests", commit=False)
    await db_session.commit()

    counters = await MetricsService.get_all_counters(db_session)
    assert counters["total_requests"] == 50


@pytest.mark.asyncio
async def test_metrics_service_increment_mixed_keys_atomic(db_session: AsyncSession):
    await MetricsService.increment_counter(db_session, "a", commit=False)
    await MetricsService.increment_counter(db_session, "b", commit=False)
    await MetricsService.increment_counter(db_session, "a", commit=False)
    await MetricsService.increment_counter(db_session, "b", commit=False)
    await MetricsService.increment_counter(db_session, "c", amount=5, commit=False)
    await db_session.commit()

    counters = await MetricsService.get_all_counters(db_session)
    assert counters["a"] == 2
    assert counters["b"] == 2
    assert counters["c"] == 5


@pytest.mark.asyncio
async def test_metrics_service_log_stats(db_session: AsyncSession):
    await LogService.save_log(
        db_session,
        client_ip="127.0.0.1",
        method="POST",
        path="/api/contact",
        status_code=200,
    )

    count, last_time = await MetricsService.get_log_stats(db_session)
    assert count == 1
    assert last_time is not None


@pytest.mark.asyncio
async def test_metrics_service_log_stats_empty(db_session: AsyncSession):
    count, last_time = await MetricsService.get_log_stats(db_session)
    assert count == 0
    assert last_time is None