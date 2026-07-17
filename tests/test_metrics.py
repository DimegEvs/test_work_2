import pytest


@pytest.mark.asyncio
async def test_metrics_empty(client):
    response = await client.get("/api/metrics")
    assert response.status_code == 200
    data = response.json()
    assert data["total_requests"] == 0
    assert data["by_status"] == {}
    assert data["by_sentiment"] == {}
    assert data["last_24h_count"] == 0
    assert data["last_request_at"] is None
    assert data["ai_available_count"] == 0
    assert data["ai_fallback_count"] == 0


@pytest.mark.asyncio
async def test_metrics_after_contact(client):
    payload = {
        "name": "Иван Иванов",
        "phone": "+79991234567",
        "email": "ivan@example.com",
        "comment": "Это тестовое обращение для проверки работы формы.",
    }
    await client.post("/api/contact", json=payload)

    response = await client.get("/api/metrics")
    assert response.status_code == 200
    data = response.json()
    assert data["total_requests"] == 1
    assert data["by_status"].get("200") == 1
    assert "neutral" in data["by_sentiment"]
    assert data["ai_available_count"] == 1
    assert data["last_24h_count"] == 1
    assert data["last_request_at"] is not None


@pytest.mark.asyncio
async def test_metrics_after_multiple_contacts(client):
    for i in range(3):
        await client.post(
            "/api/contact",
            json={
                "name": f"Пользователь {i}",
                "phone": "+79991234567",
                "email": f"user{i}@example.com",
                "comment": f"Тестовое обращение номер {i} для проверки метрик.",
            },
        )

    response = await client.get("/api/metrics")
    data = response.json()
    assert data["total_requests"] == 3
    assert data["by_status"]["200"] == 3
    assert data["last_24h_count"] == 3