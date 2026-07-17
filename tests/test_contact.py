import pytest
from unittest.mock import AsyncMock, patch


@pytest.mark.asyncio
async def test_contact_valid_data(client):
    payload = {
        "name": "Иван Иванов",
        "phone": "+79991234567",
        "email": "ivan@example.com",
        "comment": "Это тестовое обращение для проверки работы формы.",
    }
    response = await client.post("/api/contact", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "message" in data
    assert "sentiment" in data
    assert "ai_reply" in data
    assert isinstance(data["warnings"], list)


@pytest.mark.asyncio
async def test_contact_short_name(client):
    payload = {
        "name": "А",
        "phone": "+79991234567",
        "email": "ivan@example.com",
        "comment": "Это тестовое обращение для проверки работы формы.",
    }
    response = await client.post("/api/contact", json=payload)
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_contact_short_comment(client):
    payload = {
        "name": "Иван Иванов",
        "phone": "+79991234567",
        "email": "ivan@example.com",
        "comment": "коротко",
    }
    response = await client.post("/api/contact", json=payload)
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_contact_invalid_email(client):
    payload = {
        "name": "Иван Иванов",
        "phone": "+79991234567",
        "email": "not-an-email",
        "comment": "Это тестовое обращение для проверки работы формы.",
    }
    response = await client.post("/api/contact", json=payload)
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_contact_invalid_phone(client):
    payload = {
        "name": "Иван Иванов",
        "phone": "abc",
        "email": "ivan@example.com",
        "comment": "Это тестовое обращение для проверки работы формы.",
    }
    response = await client.post("/api/contact", json=payload)
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_contact_missing_field(client):
    payload = {
        "name": "Иван Иванов",
        "phone": "+79991234567",
        "comment": "Это тестовое обращение для проверки работы формы.",
    }
    response = await client.post("/api/contact", json=payload)
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_contact_ai_fallback_when_unconfigured(client):
    ai_mock = AsyncMock()
    ai_mock.analyze_sentiment = AsyncMock(return_value=("unknown", False))
    ai_mock.generate_reply = AsyncMock(return_value=("Fallback ответ", False))

    with patch("app.handlers.contact_handler.AIClient", return_value=ai_mock):
        payload = {
            "name": "Иван Иванов",
            "phone": "+79991234567",
            "email": "ivan@example.com",
            "comment": "Это тестовое обращение для проверки работы формы.",
        }
        response = await client.post("/api/contact", json=payload)

    data = response.json()
    assert data["sentiment"] == "unknown"
    assert any("AI" in w for w in data["warnings"])