import logging

import httpx
from openai import AsyncOpenAI

from app.config import settings

logger = logging.getLogger(__name__)


class AIClient:
    """
    Клиент AI-интеграции с OpenAI.

    Предоставляет анализ тональности и генерацию ответа.
    При недоступности AI использует graceful fallback.
    """

    def __init__(self) -> None:
        self._client: AsyncOpenAI | None = None
        if settings.openai_configured:
            self._client = AsyncOpenAI(
                api_key=settings.openai_api_key,
                base_url=settings.openai_base_url,
                timeout=settings.ai_timeout_seconds,
                http_client=httpx.AsyncClient(trust_env=False),
            )

    @property
    def available(self) -> bool:
        return self._client is not None

    async def check(self) -> bool:
        """
        Проверка доступности AI-сервиса.

        Returns:
            True если AI доступен, иначе False.
        """
        if not self.available:
            return False

        try:
            await self._client.chat.completions.create(
                model=settings.openai_model,
                messages=[{"role": "user", "content": "ok"}],
                max_tokens=2,
                temperature=0,
            )
            return True
        except Exception:
            return False

    async def analyze_sentiment(self, comment: str) -> tuple[str, bool]:
        """
        Анализ тональности комментария.

        Args:
            comment: Текст комментария пользователя.

        Returns:
            Кортеж (sentiment, used_ai). sentiment — positive/negative/neutral/unknown.
            used_ai — True если AI сработал, False если fallback.
        """
        if not self.available:
            return "unknown", False

        prompt = (
            "Проанализируй тональность следующего текста. "
            "Ответь одним словом: positive, negative или neutral.\n\n"
            f"Текст: {comment}"
        )

        try:
            response = await self._client.chat.completions.create(
                model=settings.openai_model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=1000,
                temperature=0,
            )
            raw = response.choices[0].message.content
            if raw is None:
                return "unknown", False
            raw = raw.strip().lower()
            if "positive" in raw:
                sentiment = "positive"
            elif "negative" in raw:
                sentiment = "negative"
            else:
                sentiment = "neutral"
            if sentiment not in ("positive", "negative", "neutral"):
                sentiment = "neutral"
            return sentiment, True
        except Exception as e:
            logger.warning(f"AI sentiment analysis failed: {e}")
            return "unknown", False

    async def generate_reply(self, name: str, comment: str) -> tuple[str, bool]:
        """
        Генерация ответа на обращение пользователя.

        Args:
            name: Имя пользователя.
            comment: Текст комментария.

        Returns:
            Кортеж (reply_text, used_ai).
        """
        if not self.available:
            return self._fallback_reply(name), False

        prompt = (
            "You are a customer support assistant. Write a polite, concise reply "
            "to the following message. Keep it under 150 words.\n\n"
            "Russian language answer"
            f"Name: {name}\n"
            f"Message: {comment}"
        )

        try:
            response = await self._client.chat.completions.create(
                model=settings.openai_model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=10000,
                temperature=0.7,
            )
            content = response.choices[0].message.content
            if content is None:
                return self._fallback_reply(name), False
            reply = content.strip()
            return reply, True
        except Exception as e:
            logger.warning(f"AI reply generation failed: {e}")
            return self._fallback_reply(name), False

    @staticmethod
    def _fallback_reply(name: str) -> str:
        return (
            f"Здравствуйте, {name}! Спасибо за обращение. "
            "Мы получили ваше сообщение и свяжемся с вами в ближайшее время."
        )
