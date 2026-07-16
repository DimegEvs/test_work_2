import logging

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
                timeout=settings.ai_timeout_seconds,
            )

    @property
    def available(self) -> bool:
        return self._client is not None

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
            "Analyze the sentiment of the following text. "
            "Respond with a single word: positive, negative, or neutral.\n\n"
            f"Text: {comment}"
        )

        try:
            response = await self._client.chat.completions.create(
                model=settings.openai_model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=10,
                temperature=0,
            )
            sentiment = response.choices[0].message.content.strip().lower()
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
            f"Name: {name}\n"
            f"Message: {comment}"
        )

        try:
            response = await self._client.chat.completions.create(
                model=settings.openai_model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=200,
                temperature=0.7,
            )
            reply = response.choices[0].message.content.strip()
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
