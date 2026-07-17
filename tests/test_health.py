import pytest
from unittest.mock import AsyncMock, patch


@pytest.mark.asyncio
async def test_health_returns_ok(client):
    response = await client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "version" in data
    assert "timestamp" in data
    assert isinstance(data["ai_available"], bool)
    assert isinstance(data["smtp_enabled"], bool)


@pytest.mark.asyncio
async def test_health_has_correct_version(client):
    from app.config import settings

    response = await client.get("/api/health")
    assert response.json()["version"] == settings.app_version


@pytest.mark.asyncio
async def test_health_ai_unavailable(client):
    with patch(
        "app.api.v1.endpoints.health.AIClient"
    ) as mock_ai_class:
        mock_ai = AsyncMock()
        mock_ai.check = AsyncMock(return_value=False)
        mock_ai_class.return_value = mock_ai

        response = await client.get("/api/health")
        data = response.json()
        assert data["ai_available"] is False


@pytest.mark.asyncio
async def test_health_smtp_unavailable(client):
    with patch("aiosmtplib.SMTP", side_effect=Exception("Connection refused")):
        response = await client.get("/api/health")
        data = response.json()
        assert data["smtp_enabled"] is False