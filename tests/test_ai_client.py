from unittest.mock import AsyncMock, patch

import pytest

from app.integrations.ai_client import AIClient


def _make_unconfigured(monkeypatch):
    monkeypatch.setattr("app.integrations.ai_client.settings.ai_enabled", False)


class TestAIClientNotAvailable:
    def test_available_is_false_when_not_configured(self, monkeypatch):
        _make_unconfigured(monkeypatch)
        client = AIClient()
        assert client.available is False

    @pytest.mark.asyncio
    async def test_check_returns_false(self, monkeypatch):
        _make_unconfigured(monkeypatch)
        client = AIClient()
        assert await client.check() is False

    @pytest.mark.asyncio
    async def test_analyze_sentiment_returns_unknown(self, monkeypatch):
        _make_unconfigured(monkeypatch)
        client = AIClient()
        sentiment, used_ai = await client.analyze_sentiment("Какой-то текст")
        assert sentiment == "unknown"
        assert used_ai is False

    @pytest.mark.asyncio
    async def test_generate_reply_returns_fallback(self, monkeypatch):
        _make_unconfigured(monkeypatch)
        client = AIClient()
        reply, used_ai = await client.generate_reply("Иван", "Текст")
        assert "Иван" in reply
        assert used_ai is False


class TestAIClientAvailable:
    @pytest.fixture
    def client(self, monkeypatch):
        monkeypatch.setattr("app.integrations.ai_client.settings.ai_enabled", True)
        monkeypatch.setattr("app.integrations.ai_client.settings.openai_api_key", "test-key")
        monkeypatch.setattr("app.integrations.ai_client.settings.openai_base_url", "https://test")
        monkeypatch.setattr("app.integrations.ai_client.settings.openai_model", "test-model")
        mock_client = AsyncMock()
        with patch("app.integrations.ai_client.AsyncOpenAI", return_value=mock_client):
            c = AIClient()
            c._client = mock_client
            return c

    @pytest.mark.asyncio
    async def test_available_is_true(self, client):
        assert client.available is True

    @pytest.mark.asyncio
    async def test_check_returns_true(self, client):
        client._client.chat.completions.create = AsyncMock(return_value=None)
        assert await client.check() is True

    @pytest.mark.asyncio
    async def test_check_returns_false_on_exception(self, client):
        client._client.chat.completions.create = AsyncMock(side_effect=RuntimeError("fail"))
        assert await client.check() is False

    @pytest.mark.asyncio
    async def test_analyze_sentiment_positive(self, client):
        mock_response = AsyncMock()
        mock_response.choices = [AsyncMock()]
        mock_response.choices[0].message.content = "positive"
        client._client.chat.completions.create = AsyncMock(return_value=mock_response)

        sentiment, used_ai = await client.analyze_sentiment("Хороший сервис!")
        assert sentiment == "positive"
        assert used_ai is True

    @pytest.mark.asyncio
    async def test_analyze_sentiment_negative(self, client):
        mock_response = AsyncMock()
        mock_response.choices = [AsyncMock()]
        mock_response.choices[0].message.content = "negative"
        client._client.chat.completions.create = AsyncMock(return_value=mock_response)

        sentiment, used_ai = await client.analyze_sentiment("Плохой сервис!")
        assert sentiment == "negative"
        assert used_ai is True

    @pytest.mark.asyncio
    async def test_analyze_sentiment_neutral(self, client):
        mock_response = AsyncMock()
        mock_response.choices = [AsyncMock()]
        mock_response.choices[0].message.content = "neutral"
        client._client.chat.completions.create = AsyncMock(return_value=mock_response)

        sentiment, used_ai = await client.analyze_sentiment("Нормально")
        assert sentiment == "neutral"
        assert used_ai is True

    @pytest.mark.asyncio
    async def test_analyze_sentiment_unknown_on_exception(self, client):
        client._client.chat.completions.create = AsyncMock(side_effect=RuntimeError("fail"))
        sentiment, used_ai = await client.analyze_sentiment("Любой текст")
        assert sentiment == "unknown"
        assert used_ai is False

    @pytest.mark.asyncio
    async def test_analyze_sentiment_none_content_fallback(self, client):
        mock_response = AsyncMock()
        mock_response.choices = [AsyncMock()]
        mock_response.choices[0].message.content = None
        client._client.chat.completions.create = AsyncMock(return_value=mock_response)

        sentiment, used_ai = await client.analyze_sentiment("Текст")
        assert sentiment == "unknown"
        assert used_ai is False

    @pytest.mark.asyncio
    async def test_generate_reply_success(self, client):
        mock_response = AsyncMock()
        mock_response.choices = [AsyncMock()]
        mock_response.choices[0].message.content = "Спасибо за обращение!"
        client._client.chat.completions.create = AsyncMock(return_value=mock_response)

        reply, used_ai = await client.generate_reply("Иван", "Вопрос по заказу")
        assert reply == "Спасибо за обращение!"
        assert used_ai is True

    @pytest.mark.asyncio
    async def test_generate_reply_fallback_on_exception(self, client):
        client._client.chat.completions.create = AsyncMock(side_effect=RuntimeError("fail"))
        reply, used_ai = await client.generate_reply("Иван", "Текст")
        assert "Иван" in reply
        assert used_ai is False

    @pytest.mark.asyncio
    async def test_generate_reply_fallback_on_none_content(self, client):
        mock_response = AsyncMock()
        mock_response.choices = [AsyncMock()]
        mock_response.choices[0].message.content = None
        client._client.chat.completions.create = AsyncMock(return_value=mock_response)

        reply, used_ai = await client.generate_reply("Иван", "Текст")
        assert "Иван" in reply
        assert used_ai is False


class TestFallbackReply:
    def test_contains_name(self):
        reply = AIClient._fallback_reply("Пётр")
        assert "Пётр" in reply

    def test_not_empty(self):
        reply = AIClient._fallback_reply("Анна")
        assert len(reply) > 20
